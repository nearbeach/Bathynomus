Installation
============

Bathynomus is a Django app. These steps create a new Django project for it, which is also the quickest way to try it
out.

You need Python 3.12 or newer. The commands are for Linux and macOS. On Windows, use ``venv\Scripts\`` instead of
``venv/bin/``.


Install the package
-------------------

.. code-block:: bash

   mkdir bathynomus-site
   cd bathynomus-site
   python3 -m venv venv
   venv/bin/pip install Bathynomus
   venv/bin/django-admin startproject site_settings .


Change the settings
-------------------

Add this to the end of ``site_settings/settings.py``:

.. code-block:: python

   from importlib.util import find_spec

   INSTALLED_APPS += [
       "Bathynomus.apps.BathynomusConfig",
       "rest_framework",
       "django_vite",
       "drf_spectacular",
       "drf_spectacular_sidecar",
   ]

   DJANGO_VITE = {
       "default": {
           "manifest_path": Path(find_spec("Bathynomus").origin).parent / "static/Bathynomus/manifest.json",
           "static_url_prefix": "Bathynomus",
       },
   }

Replace everything in ``site_settings/urls.py`` with:

.. code-block:: python

   from django.contrib import admin
   from django.urls import include, path

   urlpatterns = [
       path("admin/", admin.site.urls),
       path("", include("Bathynomus.urls.base")),
   ]

Bathynomus has to come last, as it answers every other address.


Create the database and start
-----------------------------

``createsuperuser`` asks for the name and password of the first administrator.

.. code-block:: bash

   venv/bin/python manage.py migrate
   venv/bin/python manage.py createsuperuser
   venv/bin/python manage.py runserver

Bathynomus is now at http://localhost:8000. You can log in, but there is nothing to see until you give yourself access:
continue with :doc:`first-time-setup`.


Use PostgreSQL
--------------

A new Django project uses SQLite, which is fine for trying Bathynomus out. Use PostgreSQL 15 or newer when several
people work in it at the same time.

First create a database user and a database, both called ``bathynomus``. ``createuser`` asks for a new password for the
database user. On Linux, put ``sudo -u postgres`` in front of both commands.

.. code-block:: bash

   createuser --pwprompt bathynomus
   createdb --owner bathynomus bathynomus

Then install the package Django needs for PostgreSQL. The last line waits for you to type the same password, so it does not
end up in a file. Do that again in every new terminal.

.. code-block:: bash

   venv/bin/pip install "psycopg[binary]"
   read -rs DATABASE_PASSWORD && export DATABASE_PASSWORD

Now change ``DATABASES`` in ``site_settings/settings.py``, and run ``migrate`` and ``createsuperuser`` again:

.. code-block:: python

   DATABASES = {
       "default": {
           "ENGINE": "django.db.backends.postgresql",
           "NAME": "bathynomus",
           "USER": "bathynomus",
           "PASSWORD": os.environ["DATABASE_PASSWORD"],
           "HOST": "localhost",
           "PORT": "5432",
       },
   }

This needs ``import os`` at the top of the file.


Before other people use it
--------------------------

``runserver`` and the settings above are only for trying Bathynomus out on your own computer. For a real server:

* Set ``DEBUG = False``, and fill in ``ALLOWED_HOSTS``.
* Take ``SECRET_KEY`` out of the settings file, and keep it private.
* Serve the site over HTTPS, and set ``SESSION_COOKIE_SECURE`` and ``CSRF_COOKIE_SECURE`` to ``True``.
* Set ``STATIC_ROOT``, run ``manage.py collectstatic``, and let your web server serve those files at ``STATIC_URL``.
* Run it with a WSGI server, like Gunicorn.
* Use a shared cache, like Redis, when you run more than one process. Bathynomus allows ten attempts to log in for each
  user every minute, and counts them in the cache.

``manage.py check --deploy`` finds most of what is missing. You can ignore what it says about ``MAILERS``, as Bathynomus does not
send email yet. Django explains all of it in its
`deployment checklist <https://docs.djangoproject.com/en/6.1/howto/deployment/checklist/>`_.


Update
------

Make a backup of the database first.

.. code-block:: bash

   venv/bin/pip install --upgrade Bathynomus
   venv/bin/python manage.py migrate

On a real server, also run ``collectstatic`` again and restart the server.
