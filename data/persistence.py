import bpy
import json

from dataclasses import fields, is_dataclass
from typing import get_type_hints, get_origin, get_args, TypeVar, cast
from ..solver.dynamics import DynamicsResult
from ..solver.solver import AllocationResult
from ..solver.pipeline import PipelineSample
from ..core.sampling import MotionSample
from ..core.baking import AnimationBake


FORMAT_NAME = "rcs_bake"
FORMAT_VERSION = 1.0

SERIALIZABLE_TYPES = {
    cls.__name__: cls
    for cls in (
        MotionSample,
        DynamicsResult,
        AllocationResult,
        PipelineSample,
        AnimationBake,
    )
}


def to_dict(value):
    """recursively convert supported Python values to JSON"""

    if is_dataclass(value) and not isinstance(value, type):
        return {
            field.name: to_dict(getattr(value, field.name))
            for field in fields(value)
        }

    if isinstance(value, dict):
        return {
            str(key): to_dict(item)
            for key, item in value.items()
        }

    if isinstance(value, (tuple, list)):
        return [to_dict(item) for item in value]

    if isinstance(value, (str, int, float, bool)) or value is None:
        return value

    raise TypeError(f"Unsupported serialization type: {type(value)}")


T = TypeVar("T")


def from_dict(data, cls: type[T]) -> T:
    return cast(T, _from_dict(data, cls))


def _from_dict(data, cls):
    """recursively reconstruct a dataclass from JSON"""

    if cls in (str, int, float, bool):
        return cls(data)

    origin = get_origin(cls)
    args = get_args(cls)

    if origin is tuple:
        if len(args) == 2 and args[1] is Ellipsis:
            return tuple(from_dict(item, args[0]) for item in data)

        return tuple(
            from_dict(item, item_type)
            for item, item_type in zip(data, args)
        )

    if origin is list:
        return [from_dict(item, args[0]) for item in data]

    if origin is dict:
        key_type, value_type = args
        return {
            from_dict(key, key_type): from_dict(value, value_type)
            for key, value in data.items()
        }

    if is_dataclass(cls):
        hints = get_type_hints(cls)
        return cls(**{
            field.name: from_dict(
                data[field.name],
                hints[field.name],
            )
            for field in fields(cls)
        })  # type: ignore

    if cls is type(None):
        return None

    raise TypeError("Unsupported deserialization type: {cls}")


def save_bake(bake: AnimationBake, spacecraft_id: str, overwrite=True):
    text_name = f"RCS_BAKE_{spacecraft_id}"

    document = {
        "format": FORMAT_NAME,
        "version": FORMAT_VERSION,
        "metadata": {
            "spacecraft_id": spacecraft_id
        },
        "data": to_dict(bake),
        "fingerprint": None
    }

    serialized = json.dumps(
        document,
        indent=2,
        sort_keys=True,
        allow_nan=False,
    )

    text = bpy.data.texts.get(text_name)

    if text is not None and not overwrite:
        raise FileExistsError(text_name)

    if text is None:
        text = bpy.data.texts.new(text_name)
    else:
        text.clear()

    text.write(serialized)
    return text.name


def load_bake(spacecraft_id: str) -> tuple[AnimationBake, dict]:
    text_name = f"RCS_BAKE_{spacecraft_id}"
    text = bpy.data.texts.get(text_name)

    if text is None:
        raise FileNotFoundError(text_name)

    document = json.loads(text.as_string())

    if document.get("format") != FORMAT_NAME:
        raise ValueError("Not an RCS bake")

    if document.get("version") != FORMAT_VERSION:
        raise ValueError("Unsupported bake version")

    bake = from_dict(document["data"], AnimationBake)

    return bake, document.get("metadata", {})
