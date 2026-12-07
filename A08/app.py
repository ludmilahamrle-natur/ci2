"""A small Flask interface for finding a molecule in ChEMBL by SMILES."""

import requests
from flask import Flask, render_template, request

app = Flask(__name__)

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


@app.route("/", methods=["GET", "POST"])
def index():
    smiles = ""
    compound = None
    error = None

    if request.method == "POST":
        smiles = request.form.get("smiles", "").strip()
        if not smiles:
            error = "Enter a SMILES structure to search."
        elif len(smiles) > 1000:
            error = "The SMILES input is too long. Please check the structure and try again."
        else:
            try:
                response = requests.get(
                    CHEMBL_MOLECULES_URL,
                    params={
                        "molecule_structures__canonical_smiles__flexmatch": smiles,
                        "limit": 1,
                    },
                    headers={"Accept": "application/json"},
                    timeout=(5, 25),
                )
                response.raise_for_status()
                matches = response.json().get("molecules", [])
                if matches:
                    compound = compound_details(matches[0])
                else:
                    error = "ChEMBL did not find a matching compound. Try another SMILES structure."
            except requests.Timeout:
                error = "ChEMBL did not respond in time. Please try again."
            except requests.RequestException:
                error = "The ChEMBL service could not be reached. Please try again later."
            except (ValueError, AttributeError):
                error = "ChEMBL returned data the app could not read. Please try again later."

    return render_template("index.html", smiles=smiles, compound=compound, error=error)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
