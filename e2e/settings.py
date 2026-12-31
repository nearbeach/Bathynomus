"""Settings for the browser tests - these use the files from "npm run build", so no dev server is needed"""

from local.settings import *  # noqa: F403

DJANGO_VITE['default']['dev_mode'] = False  # noqa: F405

# The real password hasher is slow on purpose
PASSWORD_HASHERS = ['django.contrib.auth.hashers.MD5PasswordHasher']
