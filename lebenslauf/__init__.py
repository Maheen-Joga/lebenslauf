"""lebenslauf: German CV and cover letter, with AGG-aware checks and a job-ad keyword match."""

from .profile import Profile, ProfileError, from_dict, load

__all__ = ["Profile", "ProfileError", "from_dict", "load"]
__version__ = "0.1.0"
