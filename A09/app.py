"""Single-page Flask app for ChEMBL lookups and 3D molecule images."""

import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from uuid import uuid4

import requests
from flask import Flask, jsonify, render_template, request, url_for

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024

CHEMBL_MOLECULES_URL = "https://www.ebi.ac.uk/chembl/api/data/molecule.json"
NOT_AVAILABLE = "Not available in ChEMBL"


def yes_no(value):
    if value is True or value == 1:
        return "Yes"
    if value is False or value == 0:
        return "No"
    return NOT_AVAILABLE


def compound_details(compound):
    properties = compound.get("molecule_properties") or {}
    structures = compound.get("molecule_structures") or {}
    chembl_id = compound.get("molecule_chembl_id") or ""

    return {
        "name": compound.get("pref_name") or NOT_AVAILABLE,
        "chembl_id": chembl_id or NOT_AVAILABLE,
        "chembl_url": f"https://www.ebi.ac.uk/chembl/explore/compound/{chembl_id}",
        "molecule_type": compound.get("molecule_type") or NOT_AVAILABLE,
        "formula": properties.get("full_molformula") or NOT_AVAILABLE,
        "molecular_weight": properties.get("full_mwt") or NOT_AVAILABLE,
        "canonical_smiles": structures.get("canonical_smiles") or NOT_AVAILABLE,
        "inchi_key": structures.get("standard_inchi_key") or NOT_AVAILABLE,
        "alogp": properties.get("alogp") or NOT_AVAILABLE,
        "hba": properties.get("hba") if properties.get("hba") is not None else NOT_AVAILABLE,
        "hbd": properties.get("hbd") if properties.get("hbd") is not None else NOT_AVAILABLE,
        "psa": properties.get("psa") or NOT_AVAILABLE,
        "rotatable_bonds": (
            properties.get("rtb") if properties.get("rtb") is not None else NOT_AVAILABLE
        ),
        "max_phase": compound.get("max_phase") or NOT_AVAILABLE,
        "first_approval": compound.get("first_approval") or NOT_AVAILABLE,
        "natural_product": yes_no(compound.get("natural_product")),
    }


def search_chembl(smiles):
    response = requests.get(
        CHEMBL_MOLECULES_URL,
        params={
            "molecule_structures__canonical_smiles__exact": smiles,
            "limit": 1,
        },
        headers={"Accept": "application/json"},
        timeout=(5, 25),
    )
    response.raise_for_status()
    payload = response.json()
    matches = payload.get("molecules", [])
    if not matches:
        return None, 0
    total_count = (payload.get("page_meta") or {}).get("total_count", 1)
    return matches[0], total_count


def create_molecule_image(smiles):
    obabel = shutil.which("obabel")
    povray = shutil.which("povray")
    if not obabel:
        raise RuntimeError("Open Babel was not found. Install it and make sure `obabel` is on PATH.")
    if not povray:
        raise RuntimeError("POV-Ray was not found. Install it and make sure `povray` is on PATH.")

    static_dir = Path(app.static_folder)
    generated_dir = static_dir / "generated"
    generated_dir.mkdir(parents=True, exist_ok=True)
    image_name = f"molecule-{uuid4().hex}.png"
    image_path = generated_dir / image_name

    with tempfile.TemporaryDirectory(prefix="render-", dir=generated_dir) as temporary_dir:
        pov_path = Path(temporary_dir) / "molecule.pov"
        subprocess.run(
            [obabel, f"-:{smiles}", "-O", str(pov_path), "--gen3D"],
            check=True,
            capture_output=True,
            text=True,
            timeout=90,
        )

        povray_args = [
            povray,
            f"+I{pov_path}",
            f"+O{image_path}",
            "+W900",
            "+H650",
            "+FN",
            "+A",
            "-D",
            f"+L{static_dir}",
        ]
        extra_library = os.environ.get("POVRAY_LIBRARY_PATH")
        if extra_library:
            povray_args.append(f"+L{extra_library}")
        subprocess.run(
            povray_args,
            check=True,
            capture_output=True,
            text=True,
            timeout=90,
        )

    if not image_path.is_file() or image_path.stat().st_size == 0:
        raise RuntimeError("POV-Ray did not create an image for this structure.")
    return image_name


@app.get("/")
def index():
    return render_template("index.html")


@app.post("/api/search")
def api_search():
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return jsonify(error="Send the SMILES structure as JSON."), 400
    smiles = body.get("smiles", "")
    if not isinstance(smiles, str) or not smiles.strip():
        return jsonify(error="Enter a SMILES structure to search."), 400
    smiles = smiles.strip()
    if len(smiles) > 1000:
        return jsonify(error="The SMILES input is too long. Please check the structure and try again."), 400

    try:
        first_match, total_count = search_chembl(smiles)
    except requests.Timeout:
        return jsonify(error="ChEMBL did not respond in time. Please try again."), 504
    except requests.RequestException:
        app.logger.exception("ChEMBL request failed")
        return jsonify(error="The ChEMBL service could not be reached. Please try again later."), 502
    except (ValueError, AttributeError):
        app.logger.exception("Could not read the ChEMBL response")
        return jsonify(error="ChEMBL returned data the app could not read."), 502

    if first_match is None:
        return jsonify(error="ChEMBL did not find a matching compound. Try another SMILES structure."), 404

    compound = compound_details(first_match)
    render_smiles = compound.get("canonical_smiles")
    if not render_smiles or render_smiles == NOT_AVAILABLE:
        render_smiles = smiles

    try:
        image_name = create_molecule_image(render_smiles)
    except (RuntimeError, subprocess.SubprocessError, OSError) as exc:
        app.logger.exception("Molecule image generation failed")
        return jsonify(error=str(exc) or "Could not generate the molecule image."), 500

    return jsonify(
        compound=compound,
        match_count=total_count,
        image_url=url_for("static", filename=f"generated/{image_name}"),
    )


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
