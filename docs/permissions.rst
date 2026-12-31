Permissions
===========

What somebody can do depends on two things:

* Their **group** has to have access to the product.
* The **permission set** they have in that group says what they can do there.

If they have access to a product through more than one group, the highest level counts.


Levels
------

A permission set has a level for products, test cases and test runs. Every level includes the ones above it in this table.

=================  =========================  =============================  ==================================
Level              Product                    Test case, and folders         Test run
=================  =========================  =============================  ==================================
No Permission      Nothing                    Nothing                        Nothing
Read Only          See the product            Read                           Read the results and the report
Edit Only          Change the details         Change and move                Record results, change the details
Add and Edit       Create products            Create                         Create test runs
Full Permission    Delete (see below)         Delete                         Delete
=================  =========================  =============================  ==================================

There is no button to delete a product yet. An administrator can tick *Is deleted* on the product in the administration
pages, which hides everything inside it too.

Creating a test run also needs *Read Only* on the test cases that go in it.

**Test run note** is for people who can only read test runs. With it, they can write notes, but not set the result.

The *administration* levels and *document* are for later versions, and do nothing yet.
