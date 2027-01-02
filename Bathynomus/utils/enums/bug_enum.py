from django.db import models
from django.utils.translation import gettext_lazy as _


class BugStatus(models.IntegerChoices):
    """
    Class of enum options for where a bug is in its life

    The order matters: from RESOLVED on, a bug needs a resolution. Reopening a bug moves it back to TRIAGED.
    """

    NEW = 0, _("New")
    TRIAGED = 1, _("Triaged")
    IN_PROGRESS = 2, _("In Progress")
    IN_REVIEW = 3, _("In Review")
    RESOLVED = 4, _("Resolved")
    VERIFIED = 5, _("Verified")
    CLOSED = 6, _("Closed")


class BugResolution(models.IntegerChoices):
    """Class of enum options for why a bug was resolved"""

    FIXED = 0, _("Fixed")
    DUPLICATE = 1, _("Duplicate")
    WONT_FIX = 2, _("Won't Fix")
    CANNOT_REPRODUCE = 3, _("Cannot Reproduce")
    WORKS_AS_INTENDED = 4, _("Works as Intended")


class BugSeverity(models.IntegerChoices):
    """Class of enum options for how bad the impact of a bug is. Priority is how urgent the fix is"""

    CRITICAL = 0, _("Critical")
    MAJOR = 1, _("Major")
    MINOR = 2, _("Minor")
    TRIVIAL = 3, _("Trivial")


class BugReproducibility(models.IntegerChoices):
    """Class of enum options for how often a bug happens"""

    ALWAYS = 0, _("Always")
    SOMETIMES = 1, _("Sometimes")
    ONCE = 2, _("Only Once")
    NOT_TRIED = 3, _("Not Tried Again")


class BugEnvironment(models.IntegerChoices):
    """Class of enum options for where a bug was found. More options will come later"""

    PRODUCTION = 0, _("Production")
    STAGING = 1, _("Staging")
    DEVELOPMENT = 2, _("Development")
    TEST = 3, _("Test")
    OTHER = 4, _("Other")


class BugType(models.IntegerChoices):
    """Class of enum options for the kind of problem"""

    FUNCTIONAL = 0, _("Functional")
    PERFORMANCE = 1, _("Performance")
    SECURITY = 2, _("Security")
    USABILITY = 3, _("Usability")
    REGRESSION = 4, _("Regression")
    OTHER = 5, _("Other")
