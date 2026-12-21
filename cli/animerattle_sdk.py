"""AnimeRattle authoring SDK (Three.js-compatible Python API) and Scene IR v1 exporter."""

from __future__ import annotations

import copy as _copy
import json
import math
from collections.abc import Mapping
from pathlib import Path

__all__ = [
    "Vec3",
    "Color",
    "Geometry",
    "SphereGeometry",
    "BoxGeometry",
    "CylinderGeometry",
    "TorusGeometry",
    "PlaneGeometry",
    "ConeGeometry",
    "CapsuleGeometry",
    "IcosahedronGeometry",
    "Material",
    "MeshBasicMaterial",
    "MeshStandardMaterial",
    "MeshPhysicalMaterial",
    "Light",
    "DirectionalLight",
    "PointLight",
    "SpotLight",
    "RectAreaLight",
    "Camera",
    "PerspectiveCamera",
    "OrthographicCamera",
    "Object3D",
    "Group",
    "Mesh",
    "Scene",
    "KeyframeTrack",
    "AnimationClip",
    "SceneExporter",
    "validate_scene_ir",
]


# ---------------------------------------------------------------------------
# Numeric / coercion helpers
# ---------------------------------------------------------------------------


def _number(
    value,
    name,
    *,
    strictly_positive=False,
    nonnegative=False,
    min_value=None,
    max_value=None,
    exclusive_max=False,
):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{name} must be a number, got {type(value).__name__}")
    out = float(value)
    if not math.isfinite(out):
        raise ValueError(f"{name} must be finite, got {out!r}")
    if strictly_positive and out <= 0:
        raise ValueError(f"{name} must be > 0, got {out:g}")
    if nonnegative and out < 0:
        raise ValueError(f"{name} must be >= 0, got {out:g}")
    if min_value is not None and out < min_value:
        raise ValueError(f"{name} must be >= {min_value}, got {out:g}")
    if max_value is not None:
        if exclusive_max and out >= max_value:
            raise ValueError(f"{name} must be < {max_value}, got {out:g}")
        if not exclusive_max and out > max_value:
            raise ValueError(f"{name} must be <= {max_value}, got {out:g}")
    return 0.0 if out == 0.0 else out


def _int_value(value, name, *, minimum=None, maximum=None):
    if isinstance(value, bool):
        raise TypeError(f"{name} must be an integer, got bool")
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    if not isinstance(value, int):
        raise TypeError(f"{name} must be an integer, got {type(value).__name__}")
    if minimum is not None and value < minimum:
        raise ValueError(f"{name} must be >= {minimum}, got {value}")
    if maximum is not None and value > maximum:
        raise ValueError(f"{name} must be <= {maximum}, got {value}")
    return int(value)


def _bool_value(value, name):
    if not isinstance(value, bool):
        raise TypeError(f"{name} must be a bool, got {type(value).__name__}")
    return value


# ---------------------------------------------------------------------------
# Vec3
# ---------------------------------------------------------------------------


def _to_vec3(value, name="vector"):
    if isinstance(value, Vec3):
        return value.clone()
    if isinstance(value, (tuple, list)):
        if len(value) != 3:
            raise ValueError(f"{name} must have exactly 3 components, got {len(value)}")
        return Vec3(value[0], value[1], value[2])
    if all(hasattr(value, axis) for axis in ("x", "y", "z")):
        return Vec3(value.x, value.y, value.z)
    if hasattr(value, "position") and not isinstance(value, (str, bytes)):
        return _to_vec3(value.position, name)
    raise TypeError(
        f"{name} must be a Vec3 or a 3-number sequence, got {type(value).__name__}"
    )


class Vec3:
    __slots__ = ("x", "y", "z")

    def __init__(self, x=0.0, y=None, z=None):
        if y is None and z is None:
            if isinstance(x, Vec3):
                x, y, z = x.x, x.y, x.z
            elif all(hasattr(x, axis) for axis in ("x", "y", "z")):
                x, y, z = x.x, x.y, x.z
            elif isinstance(x, (tuple, list)):
                if len(x) != 3:
                    raise ValueError(
                        f"Vec3 requires 3 components, got {len(x)}"
                    )
                x, y, z = x
            else:
                y, z = 0.0, 0.0
        elif y is None:
            y = 0.0
        elif z is None:
            z = 0.0
        self.x = _number(x, "x")
        self.y = _number(y, "y")
        self.z = _number(z, "z")

    def set(self, x, y=None, z=None):
        if y is None and z is None:
            v = _to_vec3(x)
            self.x, self.y, self.z = v.x, v.y, v.z
        else:
            if z is None:
                raise TypeError("Vec3.set() requires x, y and z")
            self.x = _number(x, "x")
            self.y = _number(y, "y")
            self.z = _number(z, "z")
        return self

    def copy(self, other):
        v = _to_vec3(other)
        self.x, self.y, self.z = v.x, v.y, v.z
        return self

    def clone(self):
        return Vec3(self.x, self.y, self.z)

    def to_list(self):
        return [self.x, self.y, self.z]

    def to_tuple(self):
        return (self.x, self.y, self.z)

    def add(self, other):
        v = _to_vec3(other)
        self.x += v.x
        self.y += v.y
        self.z += v.z
        return self

    def sub(self, other):
        v = _to_vec3(other)
        self.x -= v.x
        self.y -= v.y
        self.z -= v.z
        return self

    def multiply_scalar(self, scalar):
        s = _number(scalar, "scalar")
        self.x *= s
        self.y *= s
        self.z *= s
        return self

    scale = multiply_scalar
    mul = multiply_scalar

    def divide_scalar(self, scalar):
        s = _number(scalar, "scalar")
        if s == 0:
            raise ValueError("cannot divide by zero")
        self.x /= s
        self.y /= s
        self.z /= s
        return self

    def add_scaled(self, other, scalar):
        v = _to_vec3(other)
        s = _number(scalar, "scalar")
        self.x += v.x * s
        self.y += v.y * s
        self.z += v.z * s
        return self

    def dot(self, other):
        v = _to_vec3(other)
        return self.x * v.x + self.y * v.y + self.z * v.z

    def cross(self, other):
        v = _to_vec3(other)
        return Vec3(
            self.y * v.z - self.z * v.y,
            self.z * v.x - self.x * v.z,
            self.x * v.y - self.y * v.x,
        )

    def length_squared(self):
        return self.x * self.x + self.y * self.y + self.z * self.z

    def length(self):
        return math.sqrt(self.length_squared())

    def normalize(self):
        length = self.length()
        if length == 0.0:
            return self
        return self.divide_scalar(length)

    def normalized(self):
        return self.clone().normalize()

    def distance_to(self, other):
        return self.clone().sub(other).length()

    def lerp(self, other, t):
        v = _to_vec3(other)
        alpha = _number(t, "t")
        self.x += (v.x - self.x) * alpha
        self.y += (v.y - self.y) * alpha
        self.z += (v.z - self.z) * alpha
        return self

    def equals(self, other, tolerance=0.0):
        if not isinstance(other, Vec3):
            return False
        return (
            abs(self.x - other.x) <= tolerance
            and abs(self.y - other.y) <= tolerance
            and abs(self.z - other.z) <= tolerance
        )

    def __add__(self, other):
        return self.clone().add(other)

    def __sub__(self, other):
        return self.clone().sub(other)

    def __mul__(self, other):
        if isinstance(other, Vec3):
            return Vec3(self.x * other.x, self.y * other.y, self.z * other.z)
        return self.clone().multiply_scalar(other)

    def __rmul__(self, other):
        return self.__mul__(other)

    def __truediv__(self, scalar):
        return self.clone().divide_scalar(scalar)

    def __neg__(self):
        return Vec3(-self.x, -self.y, -self.z)

    def __iter__(self):
        yield self.x
        yield self.y
        yield self.z

    def __len__(self):
        return 3

    def __getitem__(self, index):
        return (self.x, self.y, self.z)[index]

    def __eq__(self, other):
        if not isinstance(other, Vec3):
            return NotImplemented
        return self.x == other.x and self.y == other.y and self.z == other.z

    def __repr__(self):
        return f"Vec3({self.x:g}, {self.y:g}, {self.z:g})"


# ---------------------------------------------------------------------------
# Color
# ---------------------------------------------------------------------------


_NAMED_COLORS = {
    "black": (0.0, 0.0, 0.0),
    "white": (1.0, 1.0, 1.0),
    "red": (1.0, 0.0, 0.0),
    "green": (0.0, 0.5019607843137255, 0.0),
    "lime": (0.0, 1.0, 0.0),
    "blue": (0.0, 0.0, 1.0),
    "yellow": (1.0, 1.0, 0.0),
    "cyan": (0.0, 1.0, 1.0),
    "aqua": (0.0, 1.0, 1.0),
    "magenta": (1.0, 0.0, 1.0),
    "fuchsia": (1.0, 0.0, 1.0),
    "gray": (0.5019607843137255, 0.5019607843137255, 0.5019607843137255),
    "grey": (0.5019607843137255, 0.5019607843137255, 0.5019607843137255),
    "silver": (0.7529411764705882, 0.7529411764705882, 0.7529411764705882),
    "maroon": (0.5019607843137255, 0.0, 0.0),
    "olive": (0.5019607843137255, 0.5019607843137255, 0.0),
    "navy": (0.0, 0.0, 0.5019607843137255),
    "teal": (0.0, 0.5019607843137255, 0.5019607843137255),
    "purple": (0.5019607843137255, 0.0, 0.5019607843137255),
    "orange": (1.0, 0.6470588235294118, 0.0),
    "pink": (1.0, 0.7529411764705882, 0.796078431372549),
    "brown": (0.6470588235294118, 0.16470588235294117, 0.16470588235294117),
    "gold": (1.0, 0.8431372549019608, 0.0),
    "skyblue": (0.5294117647058824, 0.807843137254902, 0.9215686274509803),
    "sky_blue": (0.5294117647058824, 0.807843137254902, 0.9215686274509803),
    "darkgray": (0.6627450980392157, 0.6627450980392157, 0.6627450980392157),
    "darkgrey": (0.6627450980392157, 0.6627450980392157, 0.6627450980392157),
    "lightgray": (0.8274509803921568, 0.8274509803921568, 0.8274509803921568),
    "lightgrey": (0.8274509803921568, 0.8274509803921568, 0.8274509803921568),
}


def _parse_color_string(text):
    s = text.strip().lower()
    if not s:
        raise ValueError("color string must not be empty")
    if s in _NAMED_COLORS:
        return _NAMED_COLORS[s]
    if s.startswith("#"):
        s = s[1:]
    elif s.startswith("0x"):
        s = s[2:]
    if len(s) == 3:
        s = "".join(ch * 2 for ch in s)
    if len(s) != 6:
        raise ValueError(f"invalid color string: {text!r}")
    try:
        value = int(s, 16)
    except ValueError:
        raise ValueError(f"invalid color string: {text!r}") from None
    return (
        ((value >> 16) & 0xFF) / 255.0,
        ((value >> 8) & 0xFF) / 255.0,
        (value & 0xFF) / 255.0,
    )


class Color:
    __slots__ = ("r", "g", "b")

    def __init__(self, r=1.0, g=None, b=None):
        self.r = 1.0
        self.g = 1.0
        self.b = 1.0
        self.set(r, g, b)

    def set(self, r=1.0, g=None, b=None):
        if isinstance(r, Color):
            if g is not None or b is not None:
                raise TypeError("cannot pass components with a Color instance")
            self.r, self.g, self.b = r.r, r.g, r.b
            return self
        if isinstance(r, str):
            if g is not None or b is not None:
                raise TypeError("cannot pass components with a color string")
            self.r, self.g, self.b = _parse_color_string(r)
            return self
        if isinstance(r, (tuple, list)) and g is None and b is None:
            if len(r) != 3:
                raise ValueError("color sequence must have exactly 3 components")
            r, g, b = r

        if g is None and b is None:
            if isinstance(r, bool) or not isinstance(r, (int, float)):
                raise TypeError(
                    f"color must be an int/hex, string, Color, or RGB triple; got {type(r).__name__}"
                )
            if isinstance(r, int):
                if r < 0 or r > 0xFFFFFF:
                    raise ValueError(f"hex color must be in 0x000000..0xFFFFFF, got {r:#x}")
                self.r = ((r >> 16) & 0xFF) / 255.0
                self.g = ((r >> 8) & 0xFF) / 255.0
                self.b = (r & 0xFF) / 255.0
                return self
            v = _number(r, "color component", min_value=0.0, max_value=1.0)
            self.r = self.g = self.b = v
            return self

        if g is None or b is None:
            raise TypeError("Color requires r, g and b components")
        values = [_number(r, "r"), _number(g, "g"), _number(b, "b")]
        if any(v < 0 for v in values):
            raise ValueError("color components must be >= 0")
        if any(v > 1 for v in values):
            if all(v <= 255 for v in values):
                values = [v / 255.0 for v in values]
            else:
                raise ValueError("color components must be in 0..1 or 0..255")
        self.r, self.g, self.b = values
        return self

    def copy(self, other):
        self.set(other)
        return self

    def clone(self):
        return Color(self.r, self.g, self.b)

    def to_list(self):
        return [float(self.r), float(self.g), float(self.b)]

    def to_tuple(self):
        return (float(self.r), float(self.g), float(self.b))

    def to_hex(self):
        def channel(v):
            return max(0, min(255, int(round(float(v) * 255.0))))

        return (channel(self.r) << 16) | (channel(self.g) << 8) | channel(self.b)

    get_hex = to_hex

    @classmethod
    def from_hex(cls, value):
        if isinstance(value, bool) or not isinstance(value, int):
            raise TypeError("from_hex expects an int")
        return cls(value)

    def __iter__(self):
        yield self.r
        yield self.g
        yield self.b

    def __len__(self):
        return 3

    def __getitem__(self, index):
        return (self.r, self.g, self.b)[index]

    def __eq__(self, other):
        if not isinstance(other, Color):
            return NotImplemented
        return self.r == other.r and self.g == other.g and self.b == other.b

    def __repr__(self):
        return f"Color({self.r:g}, {self.g:g}, {self.b:g})"


def _to_color(value, name="color"):
    if isinstance(value, Color):
        return value.clone()
    try:
        return Color(value)
    except (TypeError, ValueError) as exc:
        raise type(exc)(f"invalid {name}: {exc}") from None


# ---------------------------------------------------------------------------
# Geometries
# ---------------------------------------------------------------------------


class Geometry:
    type = ""

    @property
    def params(self):
        return {}

    def to_dict(self):
        return {"type": self.type, **self.params}

    def clone(self):
        return _copy.deepcopy(self)

    def __repr__(self):
        params = ", ".join(f"{k}={v!r}" for k, v in self.params.items())
        return f"{type(self).__name__}({params})"


class SphereGeometry(Geometry):
    type = "sphere"

    def __init__(self, radius=1.0, width_segments=32, height_segments=16):
        self.radius = _number(radius, "radius", strictly_positive=True)
        self.width_segments = _int_value(width_segments, "width_segments", minimum=3)
        self.height_segments = _int_value(height_segments, "height_segments", minimum=2)

    @property
    def params(self):
        return {
            "radius": self.radius,
            "width_segments": self.width_segments,
            "height_segments": self.height_segments,
        }


class BoxGeometry(Geometry):
    type = "box"

    def __init__(self, width=1.0, height=1.0, depth=1.0):
        self.width = _number(width, "width", strictly_positive=True)
        self.height = _number(height, "height", strictly_positive=True)
        self.depth = _number(depth, "depth", strictly_positive=True)

    @property
    def params(self):
        return {
            "width": self.width,
            "height": self.height,
            "depth": self.depth,
        }


class CylinderGeometry(Geometry):
    type = "cylinder"

    def __init__(self, radius_top=1.0, radius_bottom=1.0, height=1.0, radial_segments=32):
        self.radius_top = _number(radius_top, "radius_top", nonnegative=True)
        self.radius_bottom = _number(radius_bottom, "radius_bottom", nonnegative=True)
        if self.radius_top == 0.0 and self.radius_bottom == 0.0:
            raise ValueError("radius_top and radius_bottom cannot both be zero")
        self.height = _number(height, "height", strictly_positive=True)
        self.radial_segments = _int_value(radial_segments, "radial_segments", minimum=3)

    @property
    def params(self):
        return {
            "radius_top": self.radius_top,
            "radius_bottom": self.radius_bottom,
            "height": self.height,
            "radial_segments": self.radial_segments,
        }


class TorusGeometry(Geometry):
    type = "torus"

    def __init__(self, radius=1.0, tube=0.4, radial_segments=12, tubular_segments=48):
        self.radius = _number(radius, "radius", strictly_positive=True)
        self.tube = _number(tube, "tube", strictly_positive=True)
        self.radial_segments = _int_value(radial_segments, "radial_segments", minimum=3)
        self.tubular_segments = _int_value(
            tubular_segments, "tubular_segments", minimum=3
        )

    @property
    def params(self):
        return {
            "radius": self.radius,
            "tube": self.tube,
            "radial_segments": self.radial_segments,
            "tubular_segments": self.tubular_segments,
        }


class PlaneGeometry(Geometry):
    type = "plane"

    def __init__(self, width=1.0, height=1.0, width_segments=1, height_segments=1):
        self.width = _number(width, "width", strictly_positive=True)
        self.height = _number(height, "height", strictly_positive=True)
        self.width_segments = _int_value(width_segments, "width_segments", minimum=1)
        self.height_segments = _int_value(height_segments, "height_segments", minimum=1)

    @property
    def params(self):
        return {
            "width": self.width,
            "height": self.height,
            "width_segments": self.width_segments,
            "height_segments": self.height_segments,
        }


class ConeGeometry(Geometry):
    type = "cone"

    def __init__(self, radius=1.0, height=1.0, radial_segments=32):
        self.radius = _number(radius, "radius", strictly_positive=True)
        self.height = _number(height, "height", strictly_positive=True)
        self.radial_segments = _int_value(radial_segments, "radial_segments", minimum=3)

    @property
    def params(self):
        return {
            "radius": self.radius,
            "height": self.height,
            "radial_segments": self.radial_segments,
        }


class CapsuleGeometry(Geometry):
    type = "capsule"

    def __init__(self, radius=1.0, length=1.0, cap_segments=4, radial_segments=8):
        self.radius = _number(radius, "radius", strictly_positive=True)
        self.length = _number(length, "length", nonnegative=True)
        self.cap_segments = _int_value(cap_segments, "cap_segments", minimum=1)
        self.radial_segments = _int_value(radial_segments, "radial_segments", minimum=3)

    @property
    def params(self):
        return {
            "radius": self.radius,
            "length": self.length,
            "cap_segments": self.cap_segments,
            "radial_segments": self.radial_segments,
        }


class IcosahedronGeometry(Geometry):
    type = "icosahedron"

    def __init__(self, radius=1.0, detail=0):
        self.radius = _number(radius, "radius", strictly_positive=True)
        self.detail = _int_value(detail, "detail", minimum=0)

    @property
    def params(self):
        return {"radius": self.radius, "detail": self.detail}


# ---------------------------------------------------------------------------
# Materials
# ---------------------------------------------------------------------------


_VALID_TEXTURES = ("none", "checker", "marble", "wood", "noise")
_TEXTURE_SET = frozenset(_VALID_TEXTURES)


def _validate_texture(texture):
    if texture is None:
        return "none"
    if not isinstance(texture, str):
        raise TypeError(f"texture must be a string, got {type(texture).__name__}")
    normalized = texture.strip().lower()
    if normalized not in _TEXTURE_SET:
        raise ValueError(
            f"invalid texture {texture!r}; expected one of {', '.join(_VALID_TEXTURES)}"
        )
    return normalized


def _validate_optional_name(name, kind):
    if name is None:
        return None
    if not isinstance(name, str) or not name.strip():
        raise ValueError(f"{kind} name must be a non-empty string")
    return name


class Material:
    def __init__(self, name=None):
        self.name = _validate_optional_name(name, "material")

    def to_dict(self, name=None):
        raise NotImplementedError

    def _payload(
        self,
        resolved_name,
        *,
        roughness,
        metalness,
        emissive,
        transmission,
        ior,
        clearcoat,
        attenuation,
        texture,
        bump,
    ):
        final_name = self.name if resolved_name is None else resolved_name
        if final_name is None:
            final_name = "material"
        if not isinstance(final_name, str) or not final_name.strip():
            raise ValueError("material name must be a non-empty string")
        color = _to_color(self.color)
        return {
            "name": final_name,
            "color": color.to_list(),
            "roughness": _number(roughness, "roughness", min_value=0.0, max_value=1.0),
            "metalness": _number(metalness, "metalness", min_value=0.0, max_value=1.0),
            "emissive": emissive,
            "transmission": _number(
                transmission, "transmission", min_value=0.0, max_value=1.0
            ),
            "ior": _number(ior, "ior", min_value=1.0),
            "clearcoat": _number(clearcoat, "clearcoat", min_value=0.0, max_value=1.0),
            "attenuation": attenuation,
            "texture": _validate_texture(texture),
            "bump": _number(bump, "bump_scale", nonnegative=True),
        }


class MeshBasicMaterial(Material):
    """Unlit material; exported with emissive equal to its base color."""

    def __init__(self, color=0xFFFFFF, name=None, texture="none"):
        super().__init__(name=name)
        self.color = _to_color(color)
        self.texture = _validate_texture(texture)

    def to_dict(self, name=None):
        color = _to_color(self.color)
        return self._payload(
            name,
            roughness=1.0,
            metalness=0.0,
            emissive=color.to_list(),
            transmission=0.0,
            ior=1.5,
            clearcoat=0.0,
            attenuation=[1.0, 1.0, 1.0],
            texture=self.texture,
            bump=0.0,
        )


class MeshStandardMaterial(Material):
    def __init__(
        self,
        color=0xFFFFFF,
        roughness=1.0,
        metalness=0.0,
        emissive=0x000000,
        emissive_intensity=1.0,
        texture="none",
        bump_scale=0.0,
        name=None,
    ):
        super().__init__(name=name)
        self.color = _to_color(color)
        self.roughness = _number(roughness, "roughness", min_value=0.0, max_value=1.0)
        self.metalness = _number(metalness, "metalness", min_value=0.0, max_value=1.0)
        self.emissive = _to_color(emissive)
        self.emissive_intensity = _number(
            emissive_intensity, "emissive_intensity", nonnegative=True
        )
        self.texture = _validate_texture(texture)
        self.bump_scale = _number(bump_scale, "bump_scale", nonnegative=True)

    def _emissive_list(self):
        emissive = _to_color(self.emissive)
        intensity = _number(
            self.emissive_intensity, "emissive_intensity", nonnegative=True
        )
        return [
            emissive.r * intensity,
            emissive.g * intensity,
            emissive.b * intensity,
        ]

    def to_dict(self, name=None):
        return self._payload(
            name,
            roughness=self.roughness,
            metalness=self.metalness,
            emissive=self._emissive_list(),
            transmission=0.0,
            ior=1.5,
            clearcoat=0.0,
            attenuation=[1.0, 1.0, 1.0],
            texture=self.texture,
            bump=self.bump_scale,
        )


class MeshPhysicalMaterial(MeshStandardMaterial):
    def __init__(
        self,
        color=0xFFFFFF,
        roughness=1.0,
        metalness=0.0,
        emissive=0x000000,
        emissive_intensity=1.0,
        texture="none",
        bump_scale=0.0,
        transmission=0.0,
        ior=1.5,
        clearcoat=0.0,
        attenuation_color=0xFFFFFF,
        attenuation_distance=1.0,
        name=None,
    ):
        super().__init__(
            color=color,
            roughness=roughness,
            metalness=metalness,
            emissive=emissive,
            emissive_intensity=emissive_intensity,
            texture=texture,
            bump_scale=bump_scale,
            name=name,
        )
        self.transmission = _number(
            transmission, "transmission", min_value=0.0, max_value=1.0
        )
        self.ior = _number(ior, "ior", min_value=1.0)
        self.clearcoat = _number(clearcoat, "clearcoat", min_value=0.0, max_value=1.0)
        self.attenuation_color = _to_color(attenuation_color)
        self.attenuation_distance = _number(
            attenuation_distance, "attenuation_distance", strictly_positive=True
        )

    def to_dict(self, name=None):
        attenuation = _to_color(self.attenuation_color)
        _number(self.attenuation_distance, "attenuation_distance", strictly_positive=True)
        return self._payload(
            name,
            roughness=self.roughness,
            metalness=self.metalness,
            emissive=self._emissive_list(),
            transmission=self.transmission,
            ior=self.ior,
            clearcoat=self.clearcoat,
            attenuation=attenuation.to_list(),
            texture=self.texture,
            bump=self.bump_scale,
        )


# ---------------------------------------------------------------------------
# Lights
# ---------------------------------------------------------------------------


class Light:
    type = ""

    def __init__(
        self,
        color=0xFFFFFF,
        intensity=1.0,
        position=None,
        target=None,
        width=0.0,
        height=0.0,
        radius=0.0,
        name=None,
        pos=None,
    ):
        self.name = _validate_optional_name(name, "light")
        self.color = _to_color(color)
        self.intensity = _number(intensity, "intensity", nonnegative=True)
        if pos is not None:
            position = pos
        if position is None:
            position = (0.0, 1.0, 0.0)
        if target is None:
            target = (0.0, 0.0, 0.0)
        self.position = _to_vec3(position, "position")
        self.target = _to_vec3(target, "target")
        self.width = _number(width, "width", nonnegative=True)
        self.height = _number(height, "height", nonnegative=True)
        self.radius = _number(radius, "radius", nonnegative=True)

    def look_at(self, target):
        self.target = _to_vec3(target, "target")
        return self

    def to_dict(self):
        return {
            "type": self.type,
            "position": self.position.to_list(),
            "target": self.target.to_list(),
            "color": _to_color(self.color).to_list(),
            "intensity": _number(self.intensity, "intensity", nonnegative=True),
            "width": _number(self.width, "width", nonnegative=True),
            "height": _number(self.height, "height", nonnegative=True),
            "radius": _number(self.radius, "radius", nonnegative=True),
        }


class DirectionalLight(Light):
    type = "directional"

    def __init__(
        self,
        color=0xFFFFFF,
        intensity=1.0,
        position=(0.0, 1.0, 0.0),
        target=(0.0, 0.0, 0.0),
        radius=0.0,
        name=None,
        pos=None,
    ):
        super().__init__(
            color=color,
            intensity=intensity,
            position=position,
            target=target,
            width=0.0,
            height=0.0,
            radius=radius,
            name=name,
            pos=pos,
        )


class PointLight(Light):
    type = "point"

    def __init__(
        self,
        color=0xFFFFFF,
        intensity=1.0,
        position=(0.0, 1.0, 0.0),
        target=(0.0, 0.0, 0.0),
        radius=0.0,
        name=None,
        pos=None,
    ):
        super().__init__(
            color=color,
            intensity=intensity,
            position=position,
            target=target,
            width=0.0,
            height=0.0,
            radius=radius,
            name=name,
            pos=pos,
        )


class SpotLight(Light):
    type = "spot"

    def __init__(
        self,
        color=0xFFFFFF,
        intensity=1.0,
        position=(0.0, 1.0, 0.0),
        target=(0.0, 0.0, 0.0),
        radius=0.0,
        name=None,
        pos=None,
    ):
        super().__init__(
            color=color,
            intensity=intensity,
            position=position,
            target=target,
            width=0.0,
            height=0.0,
            radius=radius,
            name=name,
            pos=pos,
        )


class RectAreaLight(Light):
    type = "rect_area"

    def __init__(
        self,
        position=None,
        target=None,
        width=2.0,
        height=2.0,
        color=0xFFFFFF,
        intensity=1.0,
        radius=0.0,
        name=None,
        pos=None,
    ):
        if position is None:
            position = (0.0, 1.0, 0.0)
        super().__init__(
            color=color,
            intensity=intensity,
            position=position,
            target=target,
            width=_number(width, "width", strictly_positive=True),
            height=_number(height, "height", strictly_positive=True),
            radius=radius,
            name=name,
            pos=pos,
        )


# ---------------------------------------------------------------------------
# Cameras
# ---------------------------------------------------------------------------


class Camera:
    type = ""

    def __init__(
        self,
        position=(0.0, 0.0, 5.0),
        target=(0.0, 0.0, 0.0),
        aperture=0.0,
        focus_dist=None,
        name="Camera",
    ):
        self.name = _validate_optional_name(name, "camera") or "Camera"
        self.position = _to_vec3(position, "position")
        self.target = _to_vec3(target, "target")
        self.aperture = _number(aperture, "aperture", nonnegative=True)
        self.focus_dist = (
            None
            if focus_dist is None
            else _number(focus_dist, "focus_dist", nonnegative=True)
        )

    def look_at(self, target):
        self.target = _to_vec3(target, "target")
        return self

    def resolved_focus_dist(self):
        if self.focus_dist is not None:
            return _number(self.focus_dist, "focus_dist", nonnegative=True)
        distance = self.position.distance_to(self.target)
        return distance if distance > 1e-9 else 1.0

    def _camera_payload(self, fov):
        return {
            "type": self.type,
            "fov": _number(fov, "fov", strictly_positive=True, max_value=180.0, exclusive_max=True),
            "position": self.position.to_list(),
            "target": self.target.to_list(),
            "aperture": _number(self.aperture, "aperture", nonnegative=True),
            "focus_dist": self.resolved_focus_dist(),
        }

    def to_dict(self):
        raise NotImplementedError


class PerspectiveCamera(Camera):
    type = "perspective"

    def __init__(
        self,
        fov=45.0,
        aspect=16.0 / 9.0,
        position=(0.0, 0.0, 5.0),
        target=(0.0, 0.0, 0.0),
        aperture=0.0,
        focus_dist=None,
        name="Camera",
    ):
        super().__init__(
            position=position,
            target=target,
            aperture=aperture,
            focus_dist=focus_dist,
            name=name,
        )
        self.fov = _number(
            fov, "fov", strictly_positive=True, max_value=180.0, exclusive_max=True
        )
        self.aspect = _number(aspect, "aspect", strictly_positive=True)

    def to_dict(self):
        return self._camera_payload(self.fov)


class OrthographicCamera(Camera):
    type = "ortho"

    def __init__(
        self,
        left=-1.0,
        right=1.0,
        top=1.0,
        bottom=-1.0,
        position=(0.0, 0.0, 5.0),
        target=(0.0, 0.0, 0.0),
        aperture=0.0,
        focus_dist=None,
        fov=45.0,
        name="Camera",
    ):
        super().__init__(
            position=position,
            target=target,
            aperture=aperture,
            focus_dist=focus_dist,
            name=name,
        )
        self.left = _number(left, "left")
        self.right = _number(right, "right")
        self.top = _number(top, "top")
        self.bottom = _number(bottom, "bottom")
        if self.right <= self.left:
            raise ValueError("right must be > left")
        if self.top <= self.bottom:
            raise ValueError("top must be > bottom")
        self.fov = _number(
            fov, "fov", strictly_positive=True, max_value=180.0, exclusive_max=True
        )

    def to_dict(self):
        return self._camera_payload(self.fov)


# ---------------------------------------------------------------------------
# Scene graph
# ---------------------------------------------------------------------------


class Object3D:
    def __init__(
        self,
        name=None,
        position=(0.0, 0.0, 0.0),
        rotation=(0.0, 0.0, 0.0),
        scale=(1.0, 1.0, 1.0),
    ):
        self.name = _validate_optional_name(name, "object")
        self.position = _to_vec3(position, "position")
        self.rotation = _to_vec3(rotation, "rotation")
        self.scale = _to_vec3(scale, "scale")
        self.children = []
        self.parent = None

    def add(self, *children):
        flat = []
        for child in children:
            if isinstance(child, (list, tuple)):
                flat.extend(child)
            else:
                flat.append(child)
        for child in flat:
            if not isinstance(child, Object3D):
                raise TypeError(
                    f"Object3D.add() expects Object3D instances, got {type(child).__name__}"
                )
            if child is self:
                raise ValueError("cannot add an object as a child of itself")
            ancestor = self
            while ancestor is not None:
                if ancestor is child:
                    raise ValueError("cannot create an ancestor cycle in the scene graph")
                ancestor = ancestor.parent
            if child.parent is self:
                continue
            if child.parent is not None:
                child.parent.remove(child)
            child.parent = self
            self.children.append(child)
        return self

    def remove(self, *children):
        for child in children:
            if child in self.children:
                self.children.remove(child)
                child.parent = None
        return self

    def traverse(self, callback):
        callback(self)
        for child in list(self.children):
            child.traverse(callback)

    def get_object_by_name(self, name):
        found = None

        def visit(node):
            nonlocal found
            if found is None and node.name == name:
                found = node

        self.traverse(visit)
        return found

    def __repr__(self):
        label = f"name={self.name!r}, " if self.name is not None else ""
        return f"{type(self).__name__}({label}children={len(self.children)})"


class Group(Object3D):
    pass


class Mesh(Object3D):
    def __init__(
        self,
        geometry=None,
        material=None,
        name=None,
        position=(0.0, 0.0, 0.0),
        rotation=(0.0, 0.0, 0.0),
        scale=(1.0, 1.0, 1.0),
    ):
        super().__init__(
            name=name,
            position=position,
            rotation=rotation,
            scale=scale,
        )
        if geometry is None:
            raise ValueError("Mesh requires a geometry")
        if not isinstance(geometry, Geometry):
            raise TypeError(
                f"Mesh geometry must be a Geometry, got {type(geometry).__name__}"
            )
        if material is not None and not isinstance(material, Material):
            raise TypeError(
                f"Mesh material must be a Material or None, got {type(material).__name__}"
            )
        self.geometry = geometry
        self.material = material


class Scene(Object3D):
    def __init__(
        self,
        background=None,
        sky_top=None,
        sky_bottom=None,
        exposure=1.0,
        name="Scene",
    ):
        super().__init__(name=name)
        self.background = None if background is None else _to_color(background, "background")
        self.sky_top = None if sky_top is None else _to_color(sky_top, "sky_top")
        self.sky_bottom = None if sky_bottom is None else _to_color(sky_bottom, "sky_bottom")
        self.exposure = _number(exposure, "exposure", nonnegative=True)
        self._lights = []

    def add(self, *items):
        flat = []
        for item in items:
            if isinstance(item, (list, tuple)):
                flat.extend(item)
            else:
                flat.append(item)
        objects = []
        for item in flat:
            if isinstance(item, Light):
                if not any(existing is item for existing in self._lights):
                    self._lights.append(item)
            else:
                objects.append(item)
        if objects:
            super().add(*objects)
        return self

    @property
    def lights(self):
        return list(self._lights)

    def environment_dict(self):
        background = (
            None if self.background is None else _to_color(self.background, "background")
        )
        top = None if self.sky_top is None else _to_color(self.sky_top, "sky_top")
        bottom = (
            None if self.sky_bottom is None else _to_color(self.sky_bottom, "sky_bottom")
        )
        if top is None:
            top = background.clone() if background is not None else Color(0x000000)
        if bottom is None:
            bottom = background.clone() if background is not None else top.clone()
        return {
            "sky_top": top.to_list(),
            "sky_bottom": bottom.to_list(),
        }


# ---------------------------------------------------------------------------
# Animation
# ---------------------------------------------------------------------------


_VEC3_PROPS = ("position", "rotation", "scale", "camera_pos", "camera_target")
_SCALAR_PROPS = ("focus_dist",)
_VALID_PROPS = _VEC3_PROPS + _SCALAR_PROPS
_PROP_SET = frozenset(_VALID_PROPS)
_VALID_EASINGS = ("linear", "ease_in_out", "spring", "catmull_rom")
_EASING_SET = frozenset(_VALID_EASINGS)


class KeyframeTrack:
    def __init__(
        self,
        target_name,
        prop=None,
        times=None,
        values=None,
        easing="linear",
        *,
        property=None,
    ):
        if property is not None:
            if prop is not None and prop != property:
                raise ValueError("provide only one of prop or property")
            prop = property
        if not isinstance(target_name, str) or not target_name.strip():
            raise ValueError("target_name must be a non-empty string")
        if not isinstance(prop, str):
            raise TypeError("prop must be a string")
        prop_normalized = prop.strip().lower()
        if prop_normalized not in _PROP_SET:
            raise ValueError(
                f"invalid animation property {prop!r}; expected one of {', '.join(_VALID_PROPS)}"
            )
        if not isinstance(easing, str):
            raise TypeError("easing must be a string")
        easing_normalized = easing.strip().lower()
        if easing_normalized not in _EASING_SET:
            raise ValueError(
                f"invalid easing {easing!r}; expected one of {', '.join(_VALID_EASINGS)}"
            )
        if times is None or values is None:
            raise TypeError("times and values are required")
        if isinstance(times, (str, bytes)) or not isinstance(times, (list, tuple)):
            raise TypeError("times must be a list or tuple of numbers")
        if isinstance(values, (str, bytes)) or not isinstance(values, (list, tuple)):
            raise TypeError("values must be a list or tuple")
        if len(times) == 0:
            raise ValueError("times must contain at least one keyframe")
        if len(times) != len(values):
            raise ValueError(
                f"times and values must have the same length ({len(times)} != {len(values)})"
            )

        parsed_times = []
        previous = None
        for index, time in enumerate(times):
            value = _number(time, f"times[{index}]", nonnegative=True)
            if previous is not None and value < previous:
                raise ValueError("times must be non-decreasing")
            previous = value
            parsed_times.append(value)

        parsed_values = []
        if prop_normalized in _VEC3_PROPS:
            for index, value in enumerate(values):
                parsed_values.append(_to_vec3(value, f"values[{index}]"))
        else:
            for index, value in enumerate(values):
                if isinstance(value, (list, tuple)):
                    if len(value) != 1:
                        raise ValueError(
                            f"values[{index}] for {prop_normalized} must be a scalar number"
                        )
                    value = value[0]
                parsed_values.append(_number(value, f"values[{index}]"))

        self.target_name = target_name
        self.prop = prop_normalized
        self.easing = easing_normalized
        self.times = parsed_times
        self.values = parsed_values

    @property
    def duration(self):
        return self.times[-1] if self.times else 0.0

    @property
    def property(self):
        return self.prop

    def to_dict(self):
        if self.prop == "focus_dist":
            values = [_number(v, "value") for v in self.values]
        else:
            values = [_to_vec3(v, "value").to_list() for v in self.values]
        times = [_number(t, "time", nonnegative=True) for t in self.times]
        if len(times) == 0 or len(times) != len(values):
            raise ValueError("track times and values are inconsistent")
        return {
            "target": self.target_name,
            "property": self.prop,
            "easing": self.easing,
            "times": times,
            "values": values,
        }


class AnimationClip:
    def __init__(self, *args, tracks=None, name=None, duration=None):
        positional_tracks = None
        if len(args) == 1:
            arg = args[0]
            if isinstance(arg, str):
                if name is None:
                    name = arg
            elif isinstance(arg, KeyframeTrack):
                positional_tracks = [arg]
            elif isinstance(arg, (list, tuple)):
                positional_tracks = arg
            elif arg is None:
                pass
            else:
                raise TypeError(f"invalid AnimationClip argument: {type(arg).__name__}")
        elif len(args) == 2:
            first, second = args
            if isinstance(first, str):
                if name is None:
                    name = first
                positional_tracks = second
            elif isinstance(second, str):
                positional_tracks = first
                if name is None:
                    name = second
            elif isinstance(second, (int, float)) and not isinstance(second, bool):
                positional_tracks = first
                if duration is None:
                    duration = second
            else:
                raise TypeError("invalid AnimationClip positional arguments")
        elif len(args) == 3:
            first, second, third = args
            if isinstance(first, str) and isinstance(second, (int, float)) and not isinstance(second, bool):
                if name is None:
                    name = first
                if duration is None:
                    duration = second
                positional_tracks = third
            elif isinstance(first, str):
                positional_tracks = second
                if name is None:
                    name = first
                if duration is None:
                    duration = third
            elif isinstance(third, str):
                positional_tracks = first
                if duration is None:
                    duration = second
                if name is None:
                    name = third
            else:
                raise TypeError("invalid AnimationClip positional arguments")
        elif len(args) > 3:
            raise TypeError("AnimationClip accepts at most 3 positional arguments")

        if tracks is not None:
            positional_tracks = tracks
        if positional_tracks is None:
            positional_tracks = []
        if isinstance(positional_tracks, KeyframeTrack):
            positional_tracks = [positional_tracks]
        if not isinstance(positional_tracks, (list, tuple)):
            raise TypeError("AnimationClip tracks must be a list or tuple of KeyframeTrack")
        if name is not None and not isinstance(name, str):
            raise TypeError("AnimationClip name must be a string")
        self.name = name if name is not None else ""
        self._tracks = []
        for track in positional_tracks:
            if not isinstance(track, KeyframeTrack):
                raise TypeError(
                    f"AnimationClip tracks must be KeyframeTrack instances, got {type(track).__name__}"
                )
            self._tracks.append(track)
        self._duration = (
            None if duration is None else _number(duration, "duration", nonnegative=True)
        )

    @property
    def tracks(self):
        return self._tracks

    @property
    def duration(self):
        if self._duration is not None:
            return self._duration
        return max((track.duration for track in self._tracks), default=0.0)

    @duration.setter
    def duration(self, value):
        self._duration = _number(value, "duration", nonnegative=True)

    def add_track(self, track):
        if not isinstance(track, KeyframeTrack):
            raise TypeError(
                f"AnimationClip.add_track expects a KeyframeTrack, got {type(track).__name__}"
            )
        self._tracks.append(track)
        return self

    add = add_track

    def __iter__(self):
        return iter(self._tracks)

    def __len__(self):
        return len(self._tracks)

    def __getitem__(self, index):
        return self._tracks[index]


# ---------------------------------------------------------------------------
# Scene IR v1 export
# ---------------------------------------------------------------------------


_DEFAULT_RENDER = {
    "width": 640,
    "height": 360,
    "fps": 24,
    "frames": 1,
    "spp": 16,
    "bounces": 4,
    "denoise": True,
    "exposure": 1.0,
}
_RENDER_KEYS = tuple(_DEFAULT_RENDER.keys())


def _assign_names(items, *, default_prefix, kind):
    used = set()
    explicit_names = []
    for item in items:
        name = getattr(item, "name", None)
        if name is not None:
            if not isinstance(name, str) or not name.strip():
                raise ValueError(f"{kind} name must be a non-empty string")
            if name in used:
                raise ValueError(f"duplicate {kind} name: {name!r}")
            used.add(name)
        explicit_names.append(name)

    counters = {}
    resolved = []
    for item, explicit in zip(items, explicit_names):
        if explicit is not None:
            resolved.append(explicit)
            continue
        if default_prefix is None:
            prefix = type(item).__name__
        else:
            prefix = default_prefix
        index = counters.get(prefix, 0)
        while True:
            candidate = f"{prefix}_{index}"
            index += 1
            if candidate not in used:
                break
        counters[prefix] = index
        used.add(candidate)
        resolved.append(candidate)
    return resolved


def _collect_nodes(scene):
    nodes = []

    def visit(node):
        nodes.append(node)
        for child in node.children:
            visit(child)

    for child in scene.children:
        visit(child)
    return nodes


def _normalize_animations(animations):
    if animations is None:
        return []
    tracks = []

    def visit(value):
        if isinstance(value, AnimationClip):
            for track in value.tracks:
                visit(track)
        elif isinstance(value, KeyframeTrack):
            tracks.append(value)
        elif isinstance(value, (list, tuple)):
            for item in value:
                visit(item)
        elif hasattr(value, "__iter__") and not isinstance(value, (str, bytes, Mapping)):
            for item in value:
                visit(item)
        else:
            raise TypeError(
                f"animations must contain KeyframeTrack or AnimationClip instances, got {type(value).__name__}"
            )

    visit(animations)
    return tracks


class SceneExporter:
    @staticmethod
    def to_json(scene, camera=None, lights=None, animations=None, render_cfg=None):
        if not isinstance(scene, Scene):
            raise TypeError(f"scene must be a Scene, got {type(scene).__name__}")
        if camera is None:
            camera = PerspectiveCamera()
        if not isinstance(camera, Camera):
            raise TypeError(f"camera must be a Camera, got {type(camera).__name__}")

        if lights is None:
            light_items = list(scene.lights)
        elif isinstance(lights, Light):
            light_items = [lights]
        else:
            try:
                light_items = list(lights)
            except TypeError:
                raise TypeError(
                    "lights must be a Light, an iterable of Lights, or None"
                ) from None
        for index, light in enumerate(light_items):
            if not isinstance(light, Light):
                raise TypeError(
                    f"lights[{index}] must be a Light, got {type(light).__name__}"
                )

        render_values = dict(_DEFAULT_RENDER)
        render_values["exposure"] = _number(scene.exposure, "scene.exposure", nonnegative=True)
        if render_cfg is not None:
            if not isinstance(render_cfg, Mapping):
                raise TypeError("render_cfg must be a mapping or None")
            for key in _RENDER_KEYS:
                if key in render_cfg:
                    render_values[key] = render_cfg[key]

        render = {
            "width": _int_value(render_values["width"], "render.width", minimum=1),
            "height": _int_value(render_values["height"], "render.height", minimum=1),
            "fps": _int_value(render_values["fps"], "render.fps", minimum=1),
            "frames": _int_value(render_values["frames"], "render.frames", minimum=1),
            "spp": _int_value(render_values["spp"], "render.spp", minimum=1),
            "bounces": _int_value(render_values["bounces"], "render.bounces", minimum=0),
            "denoise": _bool_value(render_values["denoise"], "render.denoise"),
            "exposure": _number(render_values["exposure"], "render.exposure", nonnegative=True),
        }

        nodes = _collect_nodes(scene)
        node_names = _assign_names(nodes, default_prefix=None, kind="object")
        node_name_by_id = {id(node): name for node, name in zip(nodes, node_names)}
        object_name_set = set(node_names)

        unique_materials = []
        seen_materials = set()
        for node in nodes:
            if isinstance(node, Mesh) and node.material is not None:
                if not isinstance(node.material, Material):
                    raise TypeError(
                        f"Mesh {node.name!r} material must be a Material or None"
                    )
                if id(node.material) not in seen_materials:
                    seen_materials.add(id(node.material))
                    unique_materials.append(node.material)
        material_names = _assign_names(unique_materials, default_prefix="material", kind="material")
        material_name_by_id = {
            id(material): name for material, name in zip(unique_materials, material_names)
        }

        materials_json = []
        for material, resolved_name in zip(unique_materials, material_names):
            materials_json.append(material.to_dict(name=resolved_name))

        objects_json = []
        for node, resolved_name in zip(nodes, node_names):
            if isinstance(node, Mesh):
                if not isinstance(node.geometry, Geometry):
                    raise TypeError(
                        f"Mesh {resolved_name!r} geometry must be a Geometry"
                    )
                geometry_json = node.geometry.to_dict()
                if node.material is None:
                    material_ref = None
                else:
                    if not isinstance(node.material, Material):
                        raise TypeError(
                            f"Mesh {resolved_name!r} material must be a Material or None"
                        )
                    material_ref = material_name_by_id[id(node.material)]
            else:
                geometry_json = None
                material_ref = None
            parent = node.parent
            if parent is None or parent is scene:
                parent_name = None
            else:
                parent_name = node_name_by_id.get(id(parent))
                if parent_name is None:
                    raise ValueError(
                        f"object {resolved_name!r} has a parent outside the scene graph"
                    )
            objects_json.append(
                {
                    "name": resolved_name,
                    "parent": parent_name,
                    "geometry": geometry_json,
                    "material": material_ref,
                    "position": _to_vec3(node.position, "position").to_list(),
                    "rotation": _to_vec3(node.rotation, "rotation").to_list(),
                    "scale": _to_vec3(node.scale, "scale").to_list(),
                }
            )

        animation_tracks = _normalize_animations(animations)
        animations_json = []
        for track in animation_tracks:
            payload = track.to_dict()
            if track.prop in ("position", "rotation", "scale"):
                if payload["target"] not in object_name_set:
                    raise ValueError(
                        f"animation target {payload['target']!r} does not match any exported object"
                    )
            animations_json.append(payload)

        return {
            "version": 1,
            "render": render,
            "camera": camera.to_dict(),
            "environment": scene.environment_dict(),
            "lights": [light.to_dict() for light in light_items],
            "materials": materials_json,
            "objects": objects_json,
            "animations": animations_json,
        }

    @staticmethod
    def to_json_string(
        scene,
        camera=None,
        lights=None,
        animations=None,
        render_cfg=None,
        *,
        indent=2,
    ):
        payload = SceneExporter.to_json(
            scene, camera, lights, animations, render_cfg
        )
        return json.dumps(payload, indent=indent)

    @staticmethod
    def dumps(scene, camera=None, lights=None, animations=None, render_cfg=None):
        return SceneExporter.to_json_string(
            scene, camera, lights, animations, render_cfg
        )

    @staticmethod
    def save(
        path,
        scene,
        camera=None,
        lights=None,
        animations=None,
        render_cfg=None,
        *,
        indent=2,
    ):
        output_path = Path(path)
        output_path.write_text(
            SceneExporter.to_json_string(
                scene, camera, lights, animations, render_cfg, indent=indent
            )
            + "\n",
            encoding="utf-8",
        )
        return output_path


# ---------------------------------------------------------------------------
# Scene IR v1 validation
# ---------------------------------------------------------------------------


_GEOMETRY_PARAM_KEYS = {
    "sphere": ("radius", "width_segments", "height_segments"),
    "box": ("width", "height", "depth"),
    "cylinder": ("radius_top", "radius_bottom", "height", "radial_segments"),
    "torus": ("radius", "tube", "radial_segments", "tubular_segments"),
    "plane": ("width", "height", "width_segments", "height_segments"),
    "cone": ("radius", "height", "radial_segments"),
    "capsule": ("radius", "length", "cap_segments", "radial_segments"),
    "icosahedron": ("radius", "detail"),
}
_GEOMETRY_SEGMENT_PARAMS = frozenset(
    {
        "width_segments",
        "height_segments",
        "radial_segments",
        "tubular_segments",
        "cap_segments",
    }
)


def _is_number(value):
    return (
        not isinstance(value, bool)
        and isinstance(value, (int, float))
        and math.isfinite(float(value))
    )


def _is_int(value):
    return not isinstance(value, bool) and isinstance(value, int)


def validate_scene_ir(data):
    def fail(path, message):
        raise ValueError(f"invalid Scene IR at {path}: {message}")

    def require_dict(value, path):
        if not isinstance(value, dict):
            fail(path, "must be an object")
        return value

    def require_keys(value, path, expected):
        if set(value.keys()) != set(expected):
            missing = sorted(set(expected) - set(value.keys()))
            extra = sorted(set(value.keys()) - set(expected))
            fail(path, f"key mismatch (missing={missing}, extra={extra})")

    def require_vec3(value, path):
        if (
            not isinstance(value, list)
            or len(value) != 3
            or not all(_is_number(component) for component in value)
        ):
            fail(path, "must be a list of 3 finite numbers")

    def require_color(value, path, *, allow_hdr=False):
        require_vec3(value, path)
        for component in value:
            if component < 0:
                fail(path, "color components must be >= 0")
            if not allow_hdr and component > 1.0 + 1e-9:
                fail(path, "color components must be <= 1")

    def require_number(value, path, *, minimum=None, strictly_positive=False):
        if not _is_number(value):
            fail(path, "must be a finite number")
        if strictly_positive and value <= 0:
            fail(path, "must be > 0")
        if minimum is not None and value < minimum:
            fail(path, f"must be >= {minimum}")

    def require_int(value, path, *, minimum=None):
        if not _is_int(value):
            fail(path, "must be an integer")
        if minimum is not None and value < minimum:
            fail(path, f"must be >= {minimum}")

    require_dict(data, "$")
    require_keys(
        data,
        "$",
        (
            "version",
            "render",
            "camera",
            "environment",
            "lights",
            "materials",
            "objects",
            "animations",
        ),
    )
    if not _is_int(data["version"]) or data["version"] != 1:
        fail("$.version", "must be the integer 1")

    render = require_dict(data["render"], "$.render")
    require_keys(
        render,
        "$.render",
        ("width", "height", "fps", "frames", "spp", "bounces", "denoise", "exposure"),
    )
    for key in ("width", "height", "fps", "frames", "spp"):
        require_int(render[key], f"$.render.{key}", minimum=1)
    require_int(render["bounces"], "$.render.bounces", minimum=0)
    if not isinstance(render["denoise"], bool):
        fail("$.render.denoise", "must be a bool")
    require_number(render["exposure"], "$.render.exposure", minimum=0)

    camera = require_dict(data["camera"], "$.camera")
    require_keys(
        camera,
        "$.camera",
        ("type", "fov", "position", "target", "aperture", "focus_dist"),
    )
    if camera["type"] not in ("perspective", "ortho"):
        fail("$.camera.type", "must be 'perspective' or 'ortho'")
    require_number(camera["fov"], "$.camera.fov", strictly_positive=True)
    if camera["fov"] > 180:
        fail("$.camera.fov", "must be <= 180")
    require_vec3(camera["position"], "$.camera.position")
    require_vec3(camera["target"], "$.camera.target")
    require_number(camera["aperture"], "$.camera.aperture", minimum=0)
    require_number(camera["focus_dist"], "$.camera.focus_dist", minimum=0)

    environment = require_dict(data["environment"], "$.environment")
    require_keys(environment, "$.environment", ("sky_top", "sky_bottom"))
    require_color(environment["sky_top"], "$.environment.sky_top")
    require_color(environment["sky_bottom"], "$.environment.sky_bottom")

    if not isinstance(data["lights"], list):
        fail("$.lights", "must be a list")
    for index, light in enumerate(data["lights"]):
        path = f"$.lights[{index}]"
        require_dict(light, path)
        require_keys(
            light,
            path,
            ("type", "position", "target", "color", "intensity", "width", "height", "radius"),
        )
        if light["type"] not in ("rect_area", "directional", "point", "spot"):
            fail(f"{path}.type", "must be rect_area, directional, point, or spot")
        require_vec3(light["position"], f"{path}.position")
        require_vec3(light["target"], f"{path}.target")
        require_color(light["color"], f"{path}.color")
        require_number(light["intensity"], f"{path}.intensity", minimum=0)
        require_number(light["width"], f"{path}.width", minimum=0)
        require_number(light["height"], f"{path}.height", minimum=0)
        require_number(light["radius"], f"{path}.radius", minimum=0)
        if light["type"] == "rect_area":
            if light["width"] <= 0 or light["height"] <= 0:
                fail(path, "rect_area light width and height must be > 0")

    if not isinstance(data["materials"], list):
        fail("$.materials", "must be a list")
    material_names = set()
    for index, material in enumerate(data["materials"]):
        path = f"$.materials[{index}]"
        require_dict(material, path)
        require_keys(
            material,
            path,
            (
                "name",
                "color",
                "roughness",
                "metalness",
                "emissive",
                "transmission",
                "ior",
                "clearcoat",
                "attenuation",
                "texture",
                "bump",
            ),
        )
        name = material["name"]
        if not isinstance(name, str) or not name.strip():
            fail(f"{path}.name", "must be a non-empty string")
        if name in material_names:
            fail(f"{path}.name", f"duplicate material name {name!r}")
        material_names.add(name)
        require_color(material["color"], f"{path}.color")
        require_number(material["roughness"], f"{path}.roughness", minimum=0)
        if material["roughness"] > 1:
            fail(f"{path}.roughness", "must be <= 1")
        require_number(material["metalness"], f"{path}.metalness", minimum=0)
        if material["metalness"] > 1:
            fail(f"{path}.metalness", "must be <= 1")
        require_color(material["emissive"], f"{path}.emissive", allow_hdr=True)
        require_number(material["transmission"], f"{path}.transmission", minimum=0)
        if material["transmission"] > 1:
            fail(f"{path}.transmission", "must be <= 1")
        require_number(material["ior"], f"{path}.ior", minimum=1)
        require_number(material["clearcoat"], f"{path}.clearcoat", minimum=0)
        if material["clearcoat"] > 1:
            fail(f"{path}.clearcoat", "must be <= 1")
        require_color(material["attenuation"], f"{path}.attenuation")
        if material["texture"] not in _VALID_TEXTURES:
            fail(f"{path}.texture", f"must be one of {', '.join(_VALID_TEXTURES)}")
        require_number(material["bump"], f"{path}.bump", minimum=0)

    if not isinstance(data["objects"], list):
        fail("$.objects", "must be a list")
    object_names = set()
    object_parents = {}
    for index, obj in enumerate(data["objects"]):
        path = f"$.objects[{index}]"
        require_dict(obj, path)
        require_keys(
            obj,
            path,
            ("name", "parent", "geometry", "material", "position", "rotation", "scale"),
        )
        name = obj["name"]
        if not isinstance(name, str) or not name.strip():
            fail(f"{path}.name", "must be a non-empty string")
        if name in object_names:
            fail(f"{path}.name", f"duplicate object name {name!r}")
        object_names.add(name)
        parent = obj["parent"]
        if parent is not None and (not isinstance(parent, str) or not parent):
            fail(f"{path}.parent", "must be a non-empty string or null")
        object_parents[name] = parent
        material_ref = obj["material"]
        if material_ref is not None and not isinstance(material_ref, str):
            fail(f"{path}.material", "must be a string or null")
        require_vec3(obj["position"], f"{path}.position")
        require_vec3(obj["rotation"], f"{path}.rotation")
        require_vec3(obj["scale"], f"{path}.scale")
        geometry = obj["geometry"]
        if geometry is None:
            if material_ref is not None:
                fail(path, "non-mesh object with geometry null cannot have a material")
        else:
            if not isinstance(geometry, dict):
                fail(f"{path}.geometry", "must be an object or null")
            geometry_type = geometry.get("type")
            if geometry_type not in _GEOMETRY_PARAM_KEYS:
                fail(f"{path}.geometry.type", "unknown geometry type")
            expected_params = _GEOMETRY_PARAM_KEYS[geometry_type]
            require_keys(
                geometry,
                f"{path}.geometry",
                ("type",) + expected_params,
            )
            for param_name in expected_params:
                param_value = geometry[param_name]
                param_path = f"{path}.geometry.{param_name}"
                if param_name == "detail":
                    require_int(param_value, param_path, minimum=0)
                elif param_name in _GEOMETRY_SEGMENT_PARAMS:
                    require_int(param_value, param_path, minimum=1)
                elif param_name == "length":
                    require_number(param_value, param_path, minimum=0)
                elif param_name in ("radius_top", "radius_bottom"):
                    require_number(param_value, param_path, minimum=0)
                else:
                    require_number(param_value, param_path, strictly_positive=True)

    for index, obj in enumerate(data["objects"]):
        path = f"$.objects[{index}]"
        parent = obj["parent"]
        if parent is not None:
            if parent == obj["name"]:
                fail(f"{path}.parent", "object cannot be its own parent")
            if parent not in object_names:
                fail(f"{path}.parent", f"unknown parent {parent!r}")
        material_ref = obj["material"]
        if material_ref is not None and material_ref not in material_names:
            fail(f"{path}.material", f"unknown material {material_ref!r}")
    for name in object_names:
        seen = set()
        current = name
        while current is not None:
            if current in seen:
                fail("$.objects", f"parent cycle involving {name!r}")
            seen.add(current)
            current = object_parents.get(current)

    if not isinstance(data["animations"], list):
        fail("$.animations", "must be a list")
    for index, anim in enumerate(data["animations"]):
        path = f"$.animations[{index}]"
        require_dict(anim, path)
        require_keys(anim, path, ("target", "property", "easing", "times", "values"))
        if not isinstance(anim["target"], str) or not anim["target"].strip():
            fail(f"{path}.target", "must be a non-empty string")
        if anim["property"] not in _PROP_SET:
            fail(f"{path}.property", f"must be one of {', '.join(_VALID_PROPS)}")
        if anim["easing"] not in _EASING_SET:
            fail(f"{path}.easing", f"must be one of {', '.join(_VALID_EASINGS)}")
        if anim["property"] in ("position", "rotation", "scale"):
            if anim["target"] not in object_names:
                fail(f"{path}.target", f"unknown object {anim['target']!r}")
        times = anim["times"]
        values = anim["values"]
        if not isinstance(times, list) or len(times) == 0:
            fail(f"{path}.times", "must be a non-empty list")
        if not isinstance(values, list):
            fail(f"{path}.values", "must be a list")
        if len(times) != len(values):
            fail(path, "times and values must have the same length")
        previous = None
        for time_index, time in enumerate(times):
            if not _is_number(time) or time < 0:
                fail(f"{path}.times[{time_index}]", "must be a finite number >= 0")
            if previous is not None and time < previous:
                fail(f"{path}.times[{time_index}]", "must be non-decreasing")
            previous = time
        if anim["property"] == "focus_dist":
            for value_index, value in enumerate(values):
                if not _is_number(value):
                    fail(f"{path}.values[{value_index}]", "must be a finite number")
        else:
            for value_index, value in enumerate(values):
                require_vec3(value, f"{path}.values[{value_index}]")
    return None
