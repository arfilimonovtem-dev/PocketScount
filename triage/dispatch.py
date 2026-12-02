from __future__ import annotations
import json

from triage.tools import InvalidPdbIdError, StructureNotFound


def _error(block, text: str) -> dict:
    return {"type": "tool_result",
            "tool_use_id": block.id,
            "content": text,
            "is_error": True}


def run_tool(block, tools: dict) -> dict:

    fn = tools.get(block.name) 

    if fn is None:
        return _error(block, f"Unknown tool '{block.name}'. "    
                             f"Available tools: {list(tools)}")
    
    try:
        output = fn(**block.input)

    except TypeError as e:                                       
        return _error(block, f"Bad arguments for {block.name}: {e}")
    
    except (InvalidPdbIdError, StructureNotFound) as e:          
        return _error(block, f"{type(e).__name__}: {e}")
    
    except Exception as e:
        return _error(block, f"Internal error in {block.name}: {type(e).__name__}: {e}")

    try:                                                         
        content = json.dumps(output)
    except TypeError as e:
        return _error(block, f"Internal error in {block.name}: output is not JSON-serializable ({e})")

    return {"type": "tool_result",                               
            "tool_use_id": block.id,
            "content": content}