"""Parse the command-line arguments used to locate the game configuration."""
from dataclasses import dataclass
from pathlib import Path
import sys
from ctypes import ArgumentError
from typing import Optional


@dataclass
class Args:
    """Read and validate the command-line configuration-file argument."""

    @property
    def get_args(self) -> Optional[str]:
        """Return the contents of the expected configuration file."""
        args = sys.argv
        try:
            if len(args) < 2:
                raise ArgumentError("Warning: The configuration file is messing, Using default")
                
            path_file = Path.cwd() / args[1]
            if not path_file.exists():
                raise FileNotFoundError(f"Error: The file <{args[1]}> Not found")
        except ArgumentError as e:
            print(e)
            return None
        except FileNotFoundError as e:
            print(e)
            return None
        return path_file.read_text(encoding="utf-8")
