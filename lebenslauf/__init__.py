"""lebenslauf: German CV and cover letter, with AGG-aware checks and a job-ad keyword match."""

from .checks import Note, check, check_letter
from .match import match
from .profile import Profile, ProfileError, from_dict, load
from .render import cv_html, cv_text, letter_html

__all__ = ["Note", "Profile", "ProfileError", "check", "check_letter", "cv_html", "cv_text", "from_dict",
           "letter_html", "load", "match"]
__version__ = "0.1.0"
