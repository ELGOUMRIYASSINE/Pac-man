"""Load, normalize, and validate the game's JSON configuration."""

from .parse_args import dataclass, Args, Optional
import json
from pydantic import BaseModel, Field, ValidationError
from typing import List, Dict, Any


class Level(BaseModel):
    """Describe the dimensions of one maze level."""

    width: int = Field(strict=True, default=10)
    height: int = Field(strict=True, default=15)


class ValidJson(BaseModel):
    """Define validated configuration values and their defaults."""

    levels: List[Level] = Field(
        default_factory=lambda: [Level(width=x + 10, height=x + 15) for x in range(10)]
    )
    player_lives: int = Field(strict=True, default=6)
    pacgum_points: int = Field(strict=True, default=13)
    supergum_points: int = Field(strict=True, default=37)
    gost_points: int = Field(strict=True, default=42)


@dataclass
class ParseConfig:
    """Read configuration text and return its validated mapping."""

    @property
    def _clean_content(self) -> Optional[str]:
        """Remove blank lines and whole-line comments from the JSON text."""
        content1 = Args().get_args
        if content1 == None:
            return None
        content = content1.split("\n")
        json_content = []
        for line in content:
            if (
                line.strip().startswith("#")
                or line.strip().startswith("//")
                or line.strip() == ""
            ):
                continue
            else:
                json_content.append(line)
        return "".join(json_content)

    @property
    def load_json(self) -> Dict[str, Any]:
        """Validate configuration data and return it as a plain dictionary."""
        default_level = Level().model_dump()
        defaults = ValidJson().model_dump()
        if self._clean_content == None:
            return defaults
        try:
            data = json.loads(self._clean_content)
            ValidJson.model_validate(data)
        except json.JSONDecodeError:
            print("Warning: invalid json format, using default...")
            data = defaults
        except ValidationError as er:
            for e in er.errors():
                print(e["loc"][0], ":", e["msg"])
                if e["loc"][0] in [
                    "player_lives",
                    "pacgum_points",
                    "supergum_points",
                    "gost_points",
                ]:
                    data[e["loc"][0]] = defaults[e["loc"][0]]
                elif e["loc"][0] == "levels":
                    data[e["loc"][0]][e["loc"][1]][
                        e["loc"][2]
                    ] = defaults[e["loc"][0]][e["loc"][1]][
                        e["loc"][2]
                    ]

        for key in defaults:
            if key not in data:
                print(f"Warning: '{key}' is missing, using default...")
                data[key] = defaults[key]
            elif key == "player_lives" and data[key] < 1:
                print(
                    "Warning: player_lives should be more " "than 0, using default..."
                )
                data[key] = defaults[key]
            elif key not in ["highscore_file", "levels"] and data[key] < 1:
                print(f"Warning: {key} -> {data[key]} invalid, using default...")
                data[key] = defaults[key]

        if not isinstance(data.get("levels"), list):
            print(
                "Warning: 'levels' value itself is missing "
                "or invalid, using default..."
            )
            data["levels"] = defaults["levels"]

        else:
            for i, level in enumerate(data["levels"]):

                if not isinstance(level, dict):
                    print(f"Warning: levels[{i}] is invalid, using default...")
                    data["levels"][i] = default_level
                    continue

                width = level.get("width", None)
                if not width:
                    width = 10
                    print(f"Warning: levels[{i}].width is missing, " "using default...")

                if width < 1 or width > 900:
                    print(
                        f"Warning: levels[{i}].width value invalid, " "using default..."
                    )
                    width = 10

                height = level.get("height", None)
                if not height:
                    height = 10
                    print(
                        f"Warning: levels[{i}].height is missing," " using default..."
                    )

                if height < 1 or height > 900:
                    print(
                        f"Warning: levels[{i}].height value invalid, "
                        "using default..."
                    )
                    height = 10

                data["levels"][i] = {"width": width, "height": height}
        validated = ValidJson.model_validate(data)
        return validated.model_dump()
        # modeldump make the output of model validate (basemodel object) a dict
