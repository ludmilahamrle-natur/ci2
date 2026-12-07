const form = document.querySelector("#search-form");
const smilesInput = document.querySelector("#smiles");
const submitButton = document.querySelector("#submit-button");
const statusMessage = document.querySelector("#status");
const errorPanel = document.querySelector("#error-panel");
const errorMessage = document.querySelector("#error-message");
const resultPanel = document.querySelector("#result-panel");
const resultHeading = document.querySelector("#result-heading");
const chemblLink = document.querySelector("#chembl-id");
const matchCount = document.querySelector("#match-count");
const detailsList = document.querySelector("#compound-details");
const moleculeImage = document.querySelector("#molecule-image");

const detailFields = [
  ["Molecule type", "molecule_type"],
  ["Molecular formula", "formula"],
  ["Molecular weight", "molecular_weight", " g/mol"],
  ["Canonical SMILES", "canonical_smiles", "", true],
  ["Standard InChIKey", "inchi_key", "", true],
  ["ALogP", "alogp"],
  ["H-bond acceptors", "hba"],
  ["H-bond donors", "hbd"],
  ["Polar surface area", "psa", " Å²"],
  ["Rotatable bonds", "rotatable_bonds"],
  ["Maximum clinical phase", "max_phase"],
  ["First approval year", "first_approval"],
  ["Natural product", "natural_product"],
];

function showError(message) {
  errorMessage.textContent = message;
  errorPanel.hidden = false;
  resultPanel.hidden = true;
  moleculeImage.removeAttribute("src");
  moleculeImage.hidden = true;
}

function addDetail(label, value, suffix = "", code = false) {
  const row = document.createElement("div");
  const term = document.createElement("dt");
  const description = document.createElement("dd");
  term.textContent = label;
  description.textContent = `${value ?? "Not available in ChEMBL"}${suffix}`;
  if (code) description.classList.add("code-value");
  row.append(term, description);
  detailsList.append(row);
}

function displayResult(data) {
  const compound = data.compound;
  resultHeading.textContent = compound.name;
  chemblLink.textContent = compound.chembl_id;
  chemblLink.href = compound.chembl_url;
  matchCount.textContent = `FIRST MATCH · ${data.match_count} matching ${data.match_count === 1 ? "record" : "records"}`;
  detailsList.replaceChildren();
  for (const [label, key, suffix = "", code = false] of detailFields) {
    const value = compound[key];
    const displayedSuffix = value === "Not available in ChEMBL" ? "" : suffix;
    addDetail(label, value, displayedSuffix, code);
  }
  moleculeImage.src = data.image_url;
  moleculeImage.hidden = false;
  moleculeImage.onerror = () => {
    moleculeImage.hidden = true;
    showError("The compound data was found, but the generated image could not be loaded.");
  };
  errorPanel.hidden = true;
  resultPanel.hidden = false;
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const smiles = smilesInput.value.trim();
  if (!smiles) {
    showError("Enter a SMILES structure to search.");
    return;
  }

  errorPanel.hidden = true;
  resultPanel.hidden = true;
  statusMessage.textContent = "Searching ChEMBL and generating the 3D image…";
  statusMessage.hidden = false;
  submitButton.disabled = true;
  submitButton.textContent = "Working…";

  try {
    const response = await fetch(form.dataset.apiUrl, {
      method: "POST",
      headers: { "Content-Type": "application/json", Accept: "application/json" },
      body: JSON.stringify({ smiles }),
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "The search could not be completed.");
    displayResult(data);
    statusMessage.textContent = "Search complete.";
  } catch (error) {
    showError(error.message || "The server could not complete the search.");
    statusMessage.textContent = "Search failed.";
  } finally {
    statusMessage.hidden = false;
    submitButton.disabled = false;
    submitButton.textContent = "Find compound";
  }
});
