Permissions
===========

What somebody can do depends on two things:

* Their **group** has to have access to the product.
* The **permission set** they have in that group says what they can do there.

If they have access to a product through more than one group, the highest level counts.


Levels
------

A permission set has a level for products, requirements, test cases, test runs and bugs. Every level includes the ones
above it in this table.

===============  ==================  ===========================  ======================  ==================================  =============================
Level            Product             Requirement                  Test case, and folders  Test run                            Bug
===============  ==================  ===========================  ======================  ==================================  =============================
No Permission    Nothing             Nothing                      Nothing                 Nothing                             Nothing
Read Only        See the product     Read, with its coverage      Read                    Read the results and the report     Read
Edit Only        Change the details  Change, and pick test cases  Change and move         Record results, change the details  Change, and be assigned a bug
Add and Edit     Create products     Create                       Create                  Create test runs                    Report bugs
Full Permission  Delete (see below)  Delete                       Delete                  Delete                              Delete
===============  ==================  ===========================  ======================  ==================================  =============================

There is no button to delete a product yet. An administrator can tick *Is deleted* on the product in the administration
pages, which hides everything inside it too.

Creating a test run also needs *Read Only* on the test cases that go in it. So does picking the test cases that cover a
requirement. The last results a requirement shows only come from test runs the user can read.

Linking a bug to the result where it was found also needs *Read Only* on the test runs. A requirement only shows the
bugs of products where the user can read bugs.

Permission sets that existed before requirements were added got the same level for *Requirement* as they had for *Test
case*. In the same way, permission sets that existed before bugs were added got the same level for *Bug* as they had for
*Test run*. New permission sets start with *No Permission*.

**Test run note** is for people who can only read test runs. With it, they can write notes, but not set the result.

The *administration* levels and *document* are for later versions, and do nothing yet.
