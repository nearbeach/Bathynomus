Using Bathynomus
================

Your account
------------

Go to *Account*, at the top of every page, to change your password. This logs you out everywhere else. Do this the first
time you log in, as an administrator chose the password you were given.

If you forgot your password, ask an administrator for a new one.


Products
--------

A product is what you test. Requirements, test cases and test runs all belong to a product, and everybody with access to
the product can get to them.


Requirements
------------

A requirement is something the product has to do. Open a product and go to *Requirements* to add one. It has a title, a
description, a priority and a status:

=============  ===========================================================
Status         When to use it
=============  ===========================================================
Draft          It is still being written
In review      It is written, and somebody has to agree with it
Approved       Everybody agrees, so it can be built and tested
Implemented    It has been built
Rejected       It will not be built
Obsolete       It is no longer needed
=============  ===========================================================

**Coverage.** Pick the test cases that show the requirement works, with *Change test cases*. They have to be in the same
product. The requirement then shows the last result of each of them, from any test run you can read, and the same
figures as a test run. A test case that has no result yet counts as *Not run*.

Everybody who can read a requirement can see the titles of the test cases that cover it. Deleting a requirement does not
change its test cases.


Test cases
----------

Open a product and go to *Test cases*. Test cases live in folders, so create a folder first. A folder can be inside
another folder, and can only be deleted when it is empty.

A test case has a title, a priority, a type (manual or automatic), preconditions, and steps. Each step has an action and,
if you want, an expected result.

**Versions.** Saving a change creates a new version. Earlier versions stay in the version history, where you can read but
not change them. Moving a test case to another folder does not create a version.

If somebody else saved the same test case while you were editing, Bathynomus tells you instead of replacing their work.


Test runs
---------

Go to *Test runs* and create one by picking folders or single test cases. You can also pick from other products you have
access to. Everybody who can read the test run can then read those test cases in it.

A test run keeps the version each test case has at that moment. Changing or deleting a test case later does not change
the test run.

Choose *Start testing* to work through the test cases. Give each one a result, and *Save and next* brings you to the next
one that still needs a result. You can stop at any time and continue later.

=============  ===========================================================
Result         When to use it
=============  ===========================================================
Not run        Nobody has started yet
In progress    Somebody is working on it
Passed         Everything worked as expected
Failed         Something did not work as expected
Blocked        It could not be tested, because of a problem somewhere else
Skipped        You decided not to test it this time
=============  ===========================================================


Reports
-------

*Report* on a test run shows how it went:

* **Finished** is how many test cases are passed, failed, blocked or skipped, out of all of them.
* **Pass rate** is how many have passed, out of the ones that are finished.
* Every failed test case, with its notes.

Percentages are rounded down, so 100% always means everything.

*Download as CSV* gives you every result as a file for a spreadsheet. The times in it are in UTC. A text that a spreadsheet
could run as a formula gets a ``'`` in front of it.
