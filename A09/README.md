# A09 - JavaScript
This Flask application lets you enter a chemical structure in SMILES notation and look it up in the ChEMBL database.
## How to run the program
### 1. Clone the repository
```git clone https://github.com/ludmilahamrle-natur/ci2.git```

```cd ci2/A09```

### 2. Create enviroment + install requirements
```python3 -m venv .venv```

```source .venv/bin/activate```

```python3 -m pip install --upgrade pip```

```python3 pip install flask```

### 3. Start the app
```python app.py```

Open http://127.0.0.1:5000 in a web browser. Enter a SMILES string in the form and click `find compound`. The results display a 3D structure as well.
