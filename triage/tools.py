from __future__ import annotations
import re
from pathlib import Path
import requests
import gemmi
from collections import Counter



class LigandNotFound(Exception):
    pass

class InvalidPdbIdError(Exception):
    pass

class StructureNotFound(Exception):
    pass

ION_CODES = {
    # Monatomic cations
    "NA",   # Sodium
    "K",    # Potassium
    "MG",   # Magnesium
    "CA",   # Calcium
    "ZN",   # Zinc
    "MN",   # Manganese
    "FE",   # Iron
    "FE2",  # Iron(II)
    "CU",   # Copper
    "CU1",  # Copper(I)
    "CO",   # Cobalt
    "NI",   # Nickel
    "CD",   # Cadmium

    # Monatomic anions
    "CL",   # Chloride
    "BR",   # Bromide
    "IOD",  # Iodide

    # Polyatomic ions
    "NH4",  # Ammonium
    "SO4",  # Sulfate
    "PO4",  # Phosphate
    "NO3",  # Nitrate
    "SO4",
    "PO4"
}

ADDITIVE_CODES = {
    # Cryoprotectants and glycols
    "GOL",  # Glycerol
    "EDO",  # Ethylene glycol
    "PEG",  # Diethylene glycol
    "1PE",  # Pentaethylene glycol
    "MPD",  # 2-methyl-2,4-pentanediol
    "MRD",  # Another stereochemical form of MPD
    "DMS",
    "ACT",
    "FMT",
    "PG4",
    "PGE",
    "BME",

    # Buffers
    "TRS",  # Tris
    "TAM",  # Tris-related component
    "MES",  # MES
    "EPE",  # HEPES
    "MPO",  # MOPS
    "IMD",  # Imidazole
    "BCN",  # Bicine
    }

def fetch_structure(pdb_id:str): #-> dict:

    id = pdb_id.strip().upper() # uppercase the id 
    if not re.fullmatch(r"[0-9][0-9a-zA-Z]{3}", id):
        raise InvalidPdbIdError(f"{id} does not satisfy the requered format for a pdb id: digit_letter_letter_letter.")

    path = Path(f"/home/professor/PocketScout/cache/{id}.cif") # for now assume the path issue is resolved
    if not path.is_file():
        print("File is missing.")
        url = f"https://files.rcsb.org/download/{id}.cif"  # we target mmcif file

        response = requests.get(url, timeout=60)
        
        if response.status_code == 404:
            raise StructureNotFound(f"Failed to find the structure with {id} ID on PDB.")
        response.raise_for_status()    

        file_path = path
        file_path.write_bytes(response.content)
        #print(f"File fetched and saved to {file_path}")

    structure = gemmi.read_structure(str(path))



def structure_summary(pdb_id:str, block, structure) -> dict:
        resolution = block.find_value("_refine.ls_d_res_high")
        if resolution == "?" or resolution == "." or resolution is None: 
            resolution = None
        else: resolution = float(resolution)

        methods = [ None if value in ("?", ".") else gemmi.cif.as_string(value) for value in block.find_values("_exptl.method")]

        return {"pdb_id":str(pdb_id).upper(),
                "method":methods,
                "resolution_A":resolution,
                "chains": [{"name":chain.name, "n_residues":len(chain.get_polymer())} for chain in structure[0]]}

# helper

def load_structure(pdb_id:str) -> tuple:
    id = pdb_id.strip().upper()
    path = Path(f"/home/professor/PocketScout/cache/{id}.cif") # for now assume the path issue is resolved
    
    if not re.fullmatch(r"[0-9][0-9a-zA-Z]{3}", id):
            raise InvalidPdbIdError(f"{id} does not satisfy the requered format for a pdb id: digit_letter_letter_letter.")

    if not path.is_file():
            print("File is missing.")
            url = f"https://files.rcsb.org/download/{id}.cif"  # we target mmcif file
    
            response = requests.get(url, timeout=60)
            if response.status_code == 404:
                raise StructureNotFound(f"Failed to find the structure with {id} ID on PDB.")
            response.raise_for_status()
                
            file_path = path
            file_path.write_bytes(response.content)
            print(f"File fetched and saved to {file_path}")

    block = gemmi.cif.read(str(path)).sole_block()
    structure = gemmi.make_structure_from_block(block)
    structure.setup_entities()

    return block, structure

    

def quality_report(pdb_id:str): 
        # path = Path(f"/home/professor/PocketScout/cache/{str(id).upper()}.cif") # for now assume the path issue is resolved
        warnings:list[str] = []

        block, structure = load_structure(pdb_id)

        r_free = block.find_value("_refine.ls_R_factor_R_free")
        if r_free == "?" or r_free == "." or r_free is None:
            r_free = None
        else: r_free = float(r_free)

        summary = structure_summary(pdb_id, block, structure)
        
        missing_residues = {} # dict of future missing residues
        for chain in structure[0]: # just one structure, we can look into multiple structures later
            polymer = chain.get_polymer()

            if len(polymer) == 0:  # if there's nothing to compare, then skip it
                continue

            entity = structure.get_entity_of(polymer)

            if entity is None: # if file has no sequence information at all, skip it
                warnings.append(f"WARNING: {chain} - no sequence information, missing residues not checked.")
                continue

            seq_len = len(entity.full_sequence) # getting the length of the entire sequence

            modeled: list[int] = [residue.label_seq for residue in polymer]

            missing = seq_len - len(modeled) # get the number of missing elements

            gaps:list[tuple] = [] # here we record gaps

            if modeled[0] > 1:
                gaps.append((1, modeled[0]-1))


            for current, nxt in zip(modeled, modeled[1:]):
                d = nxt - current
                if d != 1:
                    gaps.append((current+1, nxt-1))

            if modeled[-1] < seq_len:
                gaps.append((modeled[-1]+1, seq_len))        

            missing_ranges:list[list] = []
            for pre, post in gaps:
                # rng = list(range(pre,post+1))
                # missing_ranges.append(rng)
                missing_ranges.append([pre, post]) # one [first, last] pair per gap

            
            missing_residues[chain.name] = missing_ranges

        return {"pdb_id":str(pdb_id).upper(),
                "method":summary["method"],
                "resolution_A":summary["resolution_A"],
                "r_free":r_free,
                "missing_residues":missing_residues,
                "warnings":warnings}





def get_resolution(pdb_id: str) -> dict:

    result = quality_report(pdb_id)
    
    return {"pdb_id":result["pdb_id"],
            "method": result["method"],
            "resolution_A": result["resolution_A"]}



def find_ligands(pdb_id:str) -> dict:
    _, structure = load_structure(id)
    model = structure[0]

    waters = 0
    ligands:list[dict] = []
    ions = []
    additives = []

    for chain in model:
        for residue in chain:
            if residue.entity_type == gemmi.EntityType.Polymer:
                continue
            name = residue.name
            if residue.entity_type == gemmi.EntityType.Water:
                waters += 1
            elif name in ION_CODES:
                ions.append(name)
            elif name in ADDITIVE_CODES:
                additives.append(name)
            else:
                ligand_record = {"residue_num": residue.seqid.num,
                                 "name": residue.name,
                                "chain": chain.name,
                                "n_heavy_atoms": sum(atom.element.atomic_number > 1 for atom in residue)}
                ligands.append(ligand_record)

    ion_records = Counter(ions)
    additives_records = Counter(additives)

    return {"pdb_id": str(pdb_id).upper(),
            "ligands": ligands,
            "ions": ion_records,
            "additives": additives_records,
            "n_waters": waters}



def ligand_match(model, ligand_name: str, chain_name=None, resnum=None):   # FIX 1
    for chain in model:
        if chain.name == chain_name or chain_name is None:
            for residue in chain:
                if residue.name == ligand_name \
                        and (residue.seqid.num == resnum or resnum is None):   # FIX 2
                    return chain, residue      # FIX 3: first matching copy, as objects
    return None  



def binding_site(pdb_id: str, ligand_name: str, chain_name=None, resnum=None, cutoff=5.0) -> dict:
    block, structure = load_structure(id)
    model = structure[0]

    records: list[dict] = []

    found = ligand_match(model, ligand_name, chain_name, resnum)

    if found is None:
        raise LigandNotFound(f"Ligand {ligand_name} was not found.")

    lig_chain, lig_residue = found

    lig_positions = [atom.pos for atom in lig_residue         
                     if atom.element.atomic_number > 1]

    for chain in model:
        for residue in chain.get_polymer():
            d_min = min((atom.pos.dist(p) for atom in residue if atom.element.atomic_number > 1
                             for p in lig_positions), default=float("inf"))  
            if d_min <= cutoff:
                record = {"chain": chain.name,        
                          "name": residue.name,
                          "label_seq": residue.label_seq,
                          "num": residue.seqid.num,
                          "min_dist_A": round(d_min, 1)}
                records.append(record)

    records.sort(key=lambda r: r["min_dist_A"])

    return {"pdb_id": pdb_id.strip().upper(),
            "ligand": {"name": lig_residue.name,
                       "chain": lig_chain.name,
                       "num": lig_residue.seqid.num},
            "cutoff_A": cutoff,
            "residues": records,
            "n_residues": len(records)}





GET_RESOLUTION = {
    "name": "get_resolution",
    "description": (
        "Look up how a PDB structure was determined and at what resolution. "
        "Returns the experimental method(s) as a list (e.g. ['X-RAY DIFFRACTION']) "
        "and the resolution in Å. resolution_A is null for methods without a "
        "resolution, such as solution NMR. Lower resolution values mean better "
        "detail. Use this tool instead of answering from memory."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "pdb_id": {"type": "string",
                       "description": "4-character PDB ID, e.g. '1HSG'."},
        },
        "required": ["pdb_id"],
    },
}

QUALITY_REPORT = {
    "name": "quality_report",
    "description": (
        "Full quality check of a PDB structure: method(s), resolution in Å "
        "(null for NMR), R-free (null if not reported), and missing residues per "
        "chain. Missing residues are given per chain as [first, last] ranges of "
        "positions in the deposited sequence that have no coordinates (e.g. "
        "[45, 74] means residues 45 to 74 inclusive), numbered in label_seq "
        "(sequence) numbering, which can differ from the author numbering used "
        "in papers. Use this to judge "
        "whether a structure is reliable enough for further work."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "pdb_id": {"type": "string",
                       "description": "4-character PDB ID, e.g. '1HSG'."},
        },
        "required": ["pdb_id"],
    },
}

FIND_LIGANDS = {
    "name": "find_ligands",
    "description": (
        "List the non-protein molecules in a PDB structure, sorted into groups: "
        "candidate ligands (with name, chain, residue number and heavy-atom "
        "count), ions, crystallization additives (glycerol, buffers, PEG and "
        "similar), and the number of waters. Ions and additives are usually "
        "experimental artifacts, not drug-like binders. Call this before "
        "binding_site to get the exact ligand name, chain and residue number."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "pdb_id": {"type": "string",
                       "description": "4-character PDB ID, e.g. '1HSG'."},
        },
        "required": ["pdb_id"],
    },
}

BINDING_SITE = {
    "name": "binding_site",
    "description": (
        "Find the protein residues that form the pocket around one ligand: every "
        "residue with a heavy atom within the cutoff distance of the ligand's "
        "heavy atoms, sorted from closest to farthest, with the minimum distance "
        "in Å. If chain_name and resnum are not given, the first copy of the "
        "ligand is used. Get the ligand name from find_ligands first; fails if "
        "the ligand is not in the structure."
        "use the ligand name and chain returned by find_ligands."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "pdb_id": {"type": "string",
                       "description": "4-character PDB ID, e.g. '1HSG'."},
            "ligand_name": {"type": "string",
                            "description": "3-letter ligand code as returned by "
                                           "find_ligands, e.g. 'MK1'."},
            "chain_name": {"type": "string",
                           "description": "Chain of the ligand copy, e.g. 'A'. Optional."},
            "resnum": {"type": "integer",
                       "description": "Residue number of the ligand copy. Optional."},
            "cutoff": {"type": "number",
                       "description": "Distance cutoff in Å. Default 5.0."},
        },
        "required": ["pdb_id", "ligand_name"],
    },
}



SCHEMAS = [GET_RESOLUTION] # for test
TOOLS = {"get_resolution": get_resolution} # for test