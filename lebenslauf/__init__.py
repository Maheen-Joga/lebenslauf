"""lebenslauf: German CV and cover letter, with AGG-aware checks and a job-ad keyword match."""

from .checks import Note, check, check_letter
from .profile import Profile, ProfileError, from_dict, load

__all__ = ["Note", "Profile", "ProfileError", "check", "check_letter", "from_dict", "load"]
__version__ = "0.1.0"
