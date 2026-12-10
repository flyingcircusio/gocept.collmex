Changes
=======

.. scriv-insert-here

.. _changelog-3.1.1:

3.1.1 (2026-12-10)
------------------

- Fix: creating several objects without ID in one transaction gave
  them all the same temporary number when this was the first write on
  a connection: the temporary number counter was reset by the lazily
  created data manager after the first number had already been handed
  out. As Collmex assigns the same generated number to the same
  temporary number, each additional object silently replaced the
  previous one in Collmex. The counter is now only reset before the
  first number of a transaction is generated.
- Fix: the write-back of IDs assigned by Collmex no longer touches
  records that cannot carry a temporary number, e.g. products:
  previously their key field was overwritten whenever its value
  happened to equal one of the temporary numbers of the transaction,
  leaving the client-side copy out of sync with Collmex.

.. _changelog-3.1:

3.1 (2026-12-08)
----------------

- Fix: the faux Collmex server now matches the real Collmex more
  closely when exporting data. INVOICE_GET fills the unit of measure
  ("Mengeneinheit") from the product's base unit if not sent, renders
  the quantity ("Menge") with the decimal places of its unit (the
  defaults of all units predefined by Collmex are mapped, e.g. "2"
  for pieces, "2,00" for hours) and defaults the price quantity
  ("Preismenge") from the product resp. to 1; PRODUCT_GET reports an
  unset price quantity as 1 instead of the NULL sentinel. Differences
  observed when pointing fc.directory's test suite at the faux server.
- New: IDs assigned by Collmex ("interne Nummernvergabe") can be
  retrieved. For customers, members and invoices created without an ID,
  a temporary number is substituted automatically; after a successful
  ``transaction.commit()`` the ID assigned by Collmex is written back
  onto the objects passed to ``create()``, and all positions of an
  invoice created with ``create_invoice()`` carry their assigned
  invoice number. The complete raw response of the last write is
  available as ``collmex.last_response``, with
  ``gocept.collmex.collmex.new_object_ids()`` extracting the
  ``NEW_OBJECT_ID`` assignments.
  (`#31 <https://github.com/flyingcircusio/gocept.collmex/issues/31>`_)
- The faux Collmex server emulates the internal numbering: it assigns
  numbers for records with empty or negative keys and reports them as
  ``NEW_OBJECT_ID`` records, so the new features can be tested offline.

.. _changelog-3.0:

3.0 (2026-10-26)
----------------

- New: ship a faux Collmex server (``gocept.collmex.faux``) that mimics
  the data exchange API and the HTML pages used by the test helpers.
  It is provided as the session-scoped pytest fixture
  ``faux_collmex`` (to be imported in ``conftest.py``), so test suites
  of ``gocept.collmex`` and of dependent projects can run without
  access to the Collmex test system. Set ``COLLMEX_FAUX=0`` and
  ``COLLMEX_TEST_LIVE=1`` (or use the new ``py3xx-live`` tox
  environments) to run against the live Collmex test system instead.
- New: the Collmex base URL can be overridden with the
  ``COLLMEX_API_URL`` environment variable.
- CI: the test workflow declares a ``concurrency`` group so pushes,
  pull requests and scheduled runs cannot use the shared Collmex test
  system at the same time. The live test runs in a dedicated
  ``py312-live`` environment; the other environments use the faux
  server and no longer need the decrypted ``collmex.ini``.
- Fix: usernames or passwords containing ``;`` or ``"`` produced an
  invalid LOGIN row (and, with user-supplied credentials, allowed CSV
  injection). The login is now written through the regular CSV writer,
  so credentials are quoted and escaped correctly.
  (Contributed by Florian Best in
  `#35 <https://github.com/flyingcircusio/gocept.collmex/pull/35>`_)
- Modernise packaging: use ``pyproject.toml`` (PEP 621) instead of
  ``setup.py`` and ``setup.cfg``.
- Convert ``gocept`` to a native (PEP 420) namespace package, this removes
  the runtime dependency on ``pkg_resources``/``setuptools``.
- Use uv instead of pip for development, building and CI.
- Drop support for Python 3.7 - 3.10.
- Add support for Python 3.12, 3.13, 3.14 and 3.15.
- New: ``get_invoices()`` supports ``only_changed`` (INVOICE_GET field 9,
  "Nur geänderte") for incremental queries.
- New: ``Collmex(..., system_identifier=...)`` overrides the system name
  sent with queries; the default remains ``'gocept.collmex'``. Collmex
  stores the date and time of the last query per system name and record
  type -- the basis of the ``only_changed`` mechanism -- so tools relying
  on it should use a dedicated name (restricted to 20 characters by
  Collmex, longer names raise ``ValueError``).
- Fix: ``get_activities()`` converts ``start_date``/``end_date`` to
  Collmex' D8 format; ``date_to_collmex()`` now passes strings through
  unchanged.
- New: ``Activity`` maps the export-only fields ``Produkt Nr`` and
  ``In Rechnung Nr``; ``InvoiceItem`` maps the trailing fields
  ``Kunden-Referenz``, ``Schreibgeschützt``, ``Anzahlung`` and
  ``Anzahlungsbetrag``, so that live API responses are mapped completely.
- New: ``ProductGroup`` (PRDGRP) and ``get_product_groups()``. The
  faux Collmex server supports creating and querying product groups,
  including the documented behaviour that a non-numeric 'Untergruppe
  von' is silently dropped.
  (Contributed by Florian Best in
  `#33 <https://github.com/flyingcircusio/gocept.collmex/pull/33>`_.)
- Integrate scriv with zest.releaser: ``fullrelease`` now collects the
  fragments from ``changelog.d`` into ``CHANGES.rst`` with the release
  version, and zest.releaser no longer rewrites the changelog itself.
- Parallelise the GitHub test workflow: only ``py312-live`` (which uses
  the shared Collmex test system) runs exclusively, all other test
  environments now run in parallel.

2.1.0 (2024-05-31)
------------------

- Update invoice items to current collmex field names.
  (`#27 <https://github.com/gocept/gocept.collmex/pull/27>`_)

- Add CustomerAgreement (CMXCAG)


2.0.1 (2023-08-23)
------------------

- Mark wheel as not universal.


2.0 (2023-08-23)
----------------

- Drop support for Python 2.7, 3.5, 3.6.

- Add support for Python 3.9, 3.10, 3.11.

- Avoid password exhaustion by using invalid username for tests.

- Fix the tests to use fewer connections.


1.9 (2019-09-02)
----------------

- Drop support for Python 3.3 and 3.4.

- Add support for Python 3.6, 3.7 and 3.8b4.

- Migrate code to GitHub.

- Update tests to new Collmex URLs.


1.8.3 (2018-03-16)
------------------

- Implemented CMXABO, only applicable for "collmex Verein".


1.8.2 (2017-01-23)
------------------

- Implemented `MITGLIED_GET` as `get_members()` and `CMXMGD`
  as `models.Member`, both only applicable for "collmex Verein".


1.8.1 (2016-06-09)
------------------

- Extend `Project` to retrieve budget and summed up work via API.


1.8.0 (2016-01-27)
------------------

- Declared compatibility with Python 3.4.

- Drop support for Python 3.2.

- Made sure tests don't use invalid credentials on test account too many times
  in a row.

- Raise ``ValueError`` if the Collmex website returned an error during
  ``Collmex.browser_login``. Until now the error was hidden, but the following
  action failed. In particular this should help to spot invalid credentials.



1.7.0 (2014-09-04)
------------------

- Use collmex.ini file given by the path in environment variable
  ``COLLMEX_INI`` if present, only otherwise look upward from the current
  directory.

- Don't log the password in our debug output.


1.6.0 (2014-08-18)
------------------

- Un-deprecate method ``Collmex.create_invoice``, it now takes care of
  automatically allocating invoice ids.

- Add ``gocept.collmex.testing.ConsoleDump`` utility that fakes a collmex
  connection, but only logs method calls.


1.5.1 (2013-12-09)
------------------

- Fix brown bag release 1.5.0


1.5.0 (2013-12-09)
------------------

- Added methods to Activity to parse/calculate the dates, times, breaks,
  duration.


1.4.4 (2013-09-25)
------------------

- Improve check for invalid credentials when ``gocept.collmex.collmex.Collmex``
  is created.

- Yield more detailed information when parsing of the ini file failed.

1.4.3 (2013-09-24)
------------------

- Fix the check for invalid credentials when ``gocept.collmex.collmex.Collmex``
  is created.


1.4.2 (2013-09-23)
------------------

- Credentials to log into Collmex can be given via an `collmex.ini` file.


1.4.1 (2013-09-16)
------------------

- Creation of test activities is now fully customizable


1.4 (2013-09-13)
----------------

- gocept.collmex is now compatible with Python 3.2 and Python 3.3!


1.3 (2013-02-22)
----------------

- Implement activities API (#11954).


1.2.1 (2012-03-09)
------------------

- Fix ``gocept.collmex.collmex.Collmex.browser_login()`` after collmex website
  changed wich included a rename of form elements.



1.2 (2012-02-21)
----------------

Note: This version was accidentally released without the changes in 1.1.1,
however, the release itself contained the changes of 1.1 and thus isn't
broken.

- Add ``Inaktiv`` attribute on ``CMXPRJ`` (projects)


1.1.1 (2012-02-17)
------------------

- Rectify previous brown-bag release.


1.1 (2012-02-17)
----------------

- Do not honour Collmex' robots.txt as of 2012-02-09. :(


1.0 (2012-01-23)
----------------

- Forced usage of Python 2.7.

- Added testing helper ``get_collmex`` to create a collmex object from
  environment variables.

- Made testing helper ``collmex_login()`` a method: ``gocept.collmex.collmex.Collmex.browser_login()``

- Modified signature of testing helper ``create_activity``, so it no longer
  needs a parameter.


0.9 (2012-01-20)
----------------

- Added testing helper ``create_activity``.


0.8 (2012-01-20)
----------------

- Added API for retrieving activities (``get_activities``).

- Updated tests and test infrastructure to recent changes in Collmex.


0.7 (2009-11-05)
----------------

- Added API for retrieving projects and creation of activities.

0.6 (2009-02-16)
----------------

- Make models robust against API changes so they don't immediately break when
  the record becomes longer.
- Updated customer model to current API.

0.5.1 (2009-01-08)
------------------

- Fixed multi-threading bug: thread-local data needs to be intialized for each
  thread.

0.5 (2008-12-19)
----------------

- Values returned from Collmex are converted to unicode.
- Cache results for the duration of the transaction.

0.4 (2008-12-11)
----------------

- Added `get_products` and `create_product`.
- Added `create_customer`.
- gocept.collmex.testing.cleanup_collmex() now only deletes any existing data,
  it does not add any sample customers or products, use the API for that.

0.3.1 (2008-12-02)
------------------

- Python 2.5 compatibility.

0.3 (2008-12-01)
----------------

- Using Windows-1252 as encoding when uploading data (used to be ISO-8859-1).
- Fixed transaction integration when upload fails.

0.2 (2008-11-28)
----------------

- Modifications for changed Collmex API.
- Added ``get_customers`` to query customers (API ``CUSTOMER_GET``).

0.1 (2008-10-14)
----------------

- first release. Supports getting and storing invoices.
