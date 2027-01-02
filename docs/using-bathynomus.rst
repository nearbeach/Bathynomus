Using Bathynomus
================

Your account
------------

Go to *Account*, at the top of every page, to change your password. This logs you out everywhere else. Do this the first
time you log in, as an administrator chose the password you were given.

If you forgot your password, ask an administrator for a new one.


Products
--------

A product is what you test. Requirements, test cases, test runs and bugs all belong to a product, and everybody with access to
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


Bugs
----

A bug is something in the product that does not work as expected. Go to *Bugs* to see them, or to report one with *Report
a bug*. Each bug gets a number, counting up in each product, so you can talk about "bug 12".

**Reporting a bug.** Only a few things are needed at first: a title, the steps to reproduce it, the expected and the
actual result, and the environment where you found it. Make the title specific, for example "Checkout fails when the cart
has 50 items", not "Checkout broken". Everything else can be filled in later.

**From a failed result.** When you save a result as *Failed*, the result page offers *Report a bug*. The new bug starts
with the steps and expected results of the test case, and your notes as the actual result. The bug is then linked to the
result. The result, and every requirement that the test case covers, show the bug.

**Severity and priority** are two different things. Severity is how bad the problem is:

=============  ===========================================================
Severity       When to use it
=============  ===========================================================
Critical       A crash, lost data, or a security problem
Major          An important feature does not work
Minor          Something does not work, but there is an easy way around it
Trivial        A cosmetic problem, like a typo
=============  ===========================================================

Priority is how soon the bug has to be fixed. That is a business decision, so a minor bug can still have a high priority.

**Environment** is where the bug was found: Production, Staging, Development, Test or Other. More options will come later.

**Assigned to** is the person who works on the bug. You can only choose people who can change the bugs of the product.

**Status.** Change it in *Status and resolution* on the bug's page:

=============  ===========================================================
Status         When to use it
=============  ===========================================================
New            Somebody reported it, and nobody has looked at it yet
Triaged        Somebody checked it, and set the severity and priority
In progress    Somebody is working on it
In review      The fix is being reviewed
Resolved       It is done, for the reason in the resolution
Verified       A tester checked the fix, and it works
Closed         Nothing more will happen with it
=============  ===========================================================

From *Resolved* on, a bug needs a **resolution**: Fixed, Duplicate, Won't fix, Cannot reproduce, or Works as intended. A
duplicate also needs the number of the original bug. To reopen a bug, set it back to *Triaged*. This removes the
resolution.

Bathynomus records when a bug was resolved and closed, and who verified it and when. Moving a bug back clears these
again. Closing a bug straight away, for example as Won't fix, does not make it verified.

If somebody else changed the status while you had the page open, Bathynomus tells you and shows their change, instead of
replacing it.

Screenshots, logs and comments on bugs are planned for a later version.


The API
-------

Everything the website does goes through an API, so other programs can do the same. For example, a test tool can record
its results in a test run.

Go to *Account* and choose *Read the API documentation*, or go to ``/api/v1/docs/``. The page lists every address, what
to send, and what comes back. You have to be logged in to read it.

**Try it out** on that page sends a real request, as you. It really changes things.

The API uses the same permissions as the website. Other programs log in with ``POST /api/v1/session/``. The documentation
explains what they have to send after that.

The description itself is at ``/api/v1/schema/``, in the OpenAPI format. Many tools can use it, for example to create a
client for the API.

