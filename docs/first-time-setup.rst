First time setup
================

Nobody has access to anything at first, and that includes administrators. Access always comes from a group. You set this
up once in the administration pages, at http://localhost:8000/admin/.

1. **Create a group.** Under *Groups* in the Bathynomus section, add a group, for example "Testers". The *Groups* under
   "Authentication and Authorization" are from Django, and Bathynomus does not use them.
2. **Create a permission set.** Under *Permission Sets*, add one, for example "Everything". Set *Bug*, *Product*,
   *Requirement*, *Test case* and *Test run* to "Full Permission". :doc:`permissions` explains every level.
3. **Add yourself to the group.** Under *User Groups*, choose your user, the group and the permission set.

Now go to http://localhost:8000 and create your first product. The group you choose there gets access to it.


Add more people
---------------

1. Under *Users*, add the user with a username and password. They can change the password themselves, under *Account*. If
   they forget it, you can set a new one here.
2. Under *User Groups*, add them to a group, with the permission set that says what they can do.

Somebody can be in more than one group, with a different permission set in each.


Give a group access to an existing product
------------------------------------------

Under *Object Assignment Tables*, choose the group and the product.


Take access away
----------------

Nothing is really deleted, so your history stays complete. Tick *Is deleted* on the user group to remove somebody from a
group, or on the object assignment to take a product away from a group.

To stop somebody from logging in at all, untick *Active* on their user.
