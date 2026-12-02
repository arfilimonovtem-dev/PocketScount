from __future__ import annotations
import json

from triage.tools import InvalidPdbIdError
from test_loop import tool_block
from triage.dispatch import run_tool

def fake_ok(pdb_id:str) -> dict:
    return {"pdb_id":pdb_id,
            "resolution_A": 2.0}

def fake_invalid(pdb_id:str) -> Exception:
    raise InvalidPdbIdError(f"{pdb_id} is not a valid PDB id.")

def fake_bug(pdb_id:str) -> KeyError:
    return {}["missing"]

TOOLS = {"fake_ok": fake_ok, "fake_invalid": fake_invalid, "fake_bug": fake_bug} # see how the tools returning garbage impact the loop

def test_success():
    block = tool_block("t1", "fake_ok", {"pdb_id": "1HSG"})
    result = run_tool(block, TOOLS)

    assert result["type"] == "tool_result"
    assert result["tool_use_id"] == "t1"
    assert not result.get("is_error", False)
    assert isinstance(result["content"], str) 
    assert json.loads(result["content"]) == {"pdb_id":"1HSG",
                                             "resolution_A":2.0}

def test_unknown_tool():
    block = tool_block("t1", "fake_nope", {"pdb_id": "1HSG"})
    result = run_tool(block, TOOLS)

    assert result["type"] == "tool_result"
    assert result["tool_use_id"] == "t1"
    assert result["is_error"] is True                
    content = result["content"]                      
    assert "fake_nope" in content                    
    for name in TOOLS:
        assert name in content


def test_bad_arguments():
    block = tool_block("t1", "fake_ok", {})
    result = run_tool(block, TOOLS)

    assert result["tool_use_id"] == "t1"
    assert result["is_error"] is True
    assert "fake_ok" in result["content"]


def test_domain_error():
    block = tool_block("t1", "fake_invalid", {"pdb_id": "XXXX"})
    result = run_tool(block, TOOLS)

    assert result["tool_use_id"] == "t1"
    assert result["is_error"] is True
    assert "InvalidPdbIdError" in result["content"]
    assert "not a valid PDB id" in result["content"]


def test_internal_error():
    block = tool_block("t1", "fake_bug", {"pdb_id": "1HSG"})  
    result = run_tool(block, TOOLS)

    assert result["tool_use_id"] == "t1"
    assert result["is_error"] is True
    assert "KeyError" in result["content"]
    assert "fake_bug" in result["content"]