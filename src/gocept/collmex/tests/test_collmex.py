import unittest
from unittest import mock

import pytest


class TestCollmex(unittest.TestCase):
    def setUp(self):
        import gocept.collmex.testing

        gocept.collmex.testing.cleanup_collmex()

    def tearDown(self):
        self.collmex.browser_login()  # reset invalid login counter

    @property
    def collmex(self):
        import gocept.collmex.testing

        return gocept.collmex.testing.get_collmex()

    @mock.patch.dict(
        "os.environ", {"collmex_credential_section": "non-existing-credentials"}
    )
    def test_missing_login_information_raises_an_exception(self):
        import gocept.collmex.collmex

        with self.assertRaises(ValueError):
            gocept.collmex.collmex.Collmex()

    def test_invalid_login_information_raises_an_exception_via_API(self):
        import gocept.collmex.collmex
        import gocept.collmex.testing

        # We need an invalid username too, as we get a different error on too
        # many wrong password attempts.
        collmex_invalid = gocept.collmex.testing.get_collmex(
            username="invalid", password="invalid"
        )
        with self.assertRaises(gocept.collmex.collmex.APIError) as err:
            collmex_invalid.get_invoices(customer_id="10000")
        self.assertEqual(
            ("101004", "Benutzer oder Kennwort nicht korrekt"),
            err.exception.args,
        )

    def test_invalid_login_information_raises_an_exception_via_browser(self):
        import gocept.collmex.testing

        # We need an invalid username too, as we get a different error on too
        # many wrong password attempts.
        collmex_invalid = gocept.collmex.testing.get_collmex(
            username="invalid", password="invalid"
        )
        with self.assertRaises(ValueError) as err:
            collmex_invalid.browser_login()
        self.assertIn(
            "Benutzer oder Kennwort nicht korrekt", err.exception.args[0]
        )

    def test_browser_login_authenticates_user_using_browser(self):
        browser = self.collmex.browser_login()
        links = browser.html.find_all("a")
        [link] = [s for s in links if "Projekt-Verbrauch" in s]
        self.assertTrue(link.get("href").endswith(",vbrp"))

    def test_get_activities_should_support_passing_project_id(self):
        import datetime

        import transaction

        import gocept.collmex.testing

        gocept.collmex.testing.create_employee()
        gocept.collmex.testing.create_project(title="Testprojekt")
        gocept.collmex.testing.create_project(title="Projektil")
        gocept.collmex.testing.create_activity(
            "Activity in test project",
            project_id="1",
            employee_id="1",
            date=datetime.date(2012, 1, 1),
        )
        gocept.collmex.testing.create_activity(
            "Activity in projektil",
            project_id="2",
            employee_id="1",
            date=datetime.date(2012, 1, 2),
        )
        transaction.commit()
        activities = self.collmex.get_activities(project_id="2")
        self.assertEqual(1, len(activities))

    def test_get_activities_should_convert_dates(self):
        import datetime

        import transaction

        import gocept.collmex.testing

        gocept.collmex.testing.create_employee()
        gocept.collmex.testing.create_project(title="Testprojekt")
        gocept.collmex.testing.create_activity(
            "Activity in test project",
            project_id="1",
            employee_id="1",
            date=datetime.date(2012, 1, 1),
        )
        transaction.commit()
        activities = self.collmex.get_activities(
            start_date=datetime.date(2012, 1, 1),
            end_date=datetime.date(2012, 1, 31),
        )
        self.assertEqual(1, len(activities))
        self.assertEqual(
            "Activity in test project", activities[0]["Beschreibung"]
        )

    def test_get_activities_should_support_only_changed(self):
        import datetime

        import transaction

        import gocept.collmex.testing

        gocept.collmex.testing.create_employee()
        gocept.collmex.testing.create_project(title="Testprojekt")
        gocept.collmex.testing.create_activity(
            "Activity in test project",
            project_id="1",
            employee_id="1",
            date=datetime.date(2012, 1, 1),
        )
        transaction.commit()
        # Use a dedicated system identifier so only this test advances
        # the corresponding watermark:
        collmex = gocept.collmex.testing.get_collmex(
            system_identifier="test-only-changed"
        )
        changed = collmex.get_activities(only_changed=1)
        self.assertIn(
            "Activity in test project",
            [activity["Beschreibung"] for activity in changed],
        )

    def test_get_activities_maps_all_columns_of_live_response(self):
        import datetime

        import transaction

        import gocept.collmex.testing

        gocept.collmex.testing.create_employee()
        gocept.collmex.testing.create_project(title="Testprojekt")
        gocept.collmex.testing.create_activity(
            "Activity in test project",
            project_id="1",
            employee_id="1",
            date=datetime.date(2012, 1, 1),
        )
        transaction.commit()
        activities = self.collmex.get_activities(project_id="1")
        self.assertEqual(1, len(activities))
        # The export-only fields are mapped instead of landing in
        # _unmapped:
        self.assertEqual([], activities[0]._unmapped)
        self.assertEqual("TEST", activities[0]["Produkt Nr"])
        self.assertIsNone(activities[0]["In Rechnung Nr"])

    def _create_invoice(self, collmex, text):
        import gocept.collmex.model
        import gocept.collmex.testing

        gocept.collmex.testing.create_customer()
        gocept.collmex.testing.create_product()
        item = gocept.collmex.model.InvoiceItem()
        item["Kunden-Nr"] = "10000"
        item["Menge"] = 3
        item["Produktnummer"] = "TEST"
        item["Rechnungstext"] = text
        item["Positionstyp"] = 0
        collmex.create_invoice([item])
        import transaction

        transaction.commit()

    def test_get_invoices_should_support_only_changed(self):
        import transaction

        import gocept.collmex.testing

        self._create_invoice(self.collmex, "only changed 1")

        collmex = gocept.collmex.testing.get_collmex(
            system_identifier="test-only-changed"
        )
        # The system identifier was not used for a while (or never),
        # so the new invoice counts as changed:
        changed = collmex.get_invoices(only_changed=1)
        self.assertEqual(
            ["only changed 1"], [item["Rechnungstext"] for item in changed]
        )
        transaction.abort()  # discard query cache

        # An invoice created after the last query is reported as
        # changed. (Collmex stores the watermark with minute
        # granularity and asynchronously, so records changed in the
        # same minute as the query may be reported again -- we only
        # assert the reliable part.)
        self._create_invoice(collmex, "only changed 2")
        changed = collmex.get_invoices(only_changed=1)
        self.assertIn(
            "only changed 2", [item["Rechnungstext"] for item in changed]
        )

    def test_get_invoices_maps_all_columns_of_live_response(self):
        self._create_invoice(self.collmex, "invoice mapping")
        invoices = self.collmex.get_invoices()
        self.assertEqual(1, len(invoices))
        self.assertEqual([], invoices[0]._unmapped)
        self.assertEqual("invoice mapping", invoices[0]["Rechnungstext"])

    def test_get_activities_should_pass_all_parameters(self):
        import datetime

        collmex = self.collmex
        query = collmex._query_objects = mock.Mock()
        collmex.get_activities(
            project_id=mock.sentinel.project_id,
            employee_id=mock.sentinel.employee_id,
            start_date=datetime.date(2026, 1, 23),
            end_date=datetime.date(2026, 2, 28),
            only_non_billed=mock.sentinel.only_non_billed,
            billable=mock.sentinel.billable,
            only_non_internal=mock.sentinel.only_non_internal,
            only_changed=mock.sentinel.only_changed,
        )
        query.assert_called_with(
            "ACTIVITIES_GET",
            mock.sentinel.project_id,
            "1",  # Company id
            mock.sentinel.employee_id,
            "20260123",  # start date, converted to Collmex' D8 format
            "20260228",  # end date, converted to Collmex' D8 format
            mock.sentinel.only_non_billed,
            mock.sentinel.billable,
            mock.sentinel.only_non_internal,
            mock.sentinel.only_changed,
            "gocept.collmex",
        )  # system identifier

    def test_get_invoices_should_pass_all_parameters(self):
        import datetime

        collmex = self.collmex
        query = collmex._query_objects = mock.Mock()
        collmex.get_invoices(
            invoice_id=mock.sentinel.invoice_id,
            customer_id=mock.sentinel.customer_id,
            start_date=datetime.date(2026, 1, 23),
            end_date=datetime.date(2026, 2, 28),
            only_changed=mock.sentinel.only_changed,
        )
        query.assert_called_with(
            "INVOICE_GET",
            mock.sentinel.invoice_id,
            "1",  # Company id
            mock.sentinel.customer_id,
            "20260123",  # start date, converted to Collmex' D8 format
            "20260228",  # end date, converted to Collmex' D8 format
            0,  # Nur ausgegebene
            0,  # Rueckgabe-Format
            mock.sentinel.only_changed,
            "gocept.collmex",
        )  # system identifier

    def test_get_product_groups_sends_satzart_only(self):
        # PRODUCT_GROUPS_GET takes no query parameters beyond the
        # satzart (Collmex API docs, "Produktgruppen abfragen"):
        collmex = self.collmex
        query = collmex._query_objects = mock.Mock()
        collmex.get_product_groups()
        query.assert_called_with("PRODUCT_GROUPS_GET")

    def test_get_product_groups_roundtrip(self):
        import transaction

        import gocept.collmex.model

        main = gocept.collmex.model.ProductGroup()
        main["Produktgruppe Nr"] = "1"
        main["Bezeichnung"] = "Hauptproduktgruppe"
        self.collmex.create(main)
        transaction.commit()

        # 'Untergruppe von' references the parent group by number; the
        # parent group must already exist:
        group = gocept.collmex.model.ProductGroup()
        group["Produktgruppe Nr"] = "2"
        group["Bezeichnung"] = "Testproduktgruppe"
        group["Untergruppe von"] = "1"
        self.collmex.create(group)
        transaction.commit()

        groups = self.collmex.get_product_groups()
        # Collmex' server-side processing is asynchronous, so we do not
        # rely on the exact contents or ordering of the response:
        self.assertIn("Hauptproduktgruppe", [g["Bezeichnung"] for g in groups])
        self.assertIn("Testproduktgruppe", [g["Bezeichnung"] for g in groups])
        # All columns of the PRDGRP responses are mapped:
        self.assertEqual([], [u for g in groups for u in g._unmapped])
        group = next(
            g for g in groups if g["Bezeichnung"] == "Testproduktgruppe"
        )
        self.assertEqual("2", group["Produktgruppe Nr"])
        self.assertEqual("1", group["Untergruppe von"])

    def test_collmex__Collmex__get_projects__1(self):
        """It returns same project twice for both configured rates."""
        import transaction

        import gocept.collmex.testing

        gocept.collmex.testing.create_project(title="Testprojekt")
        transaction.commit()
        projects = self.collmex.get_projects()
        self.assertEqual(2, len(projects))
        self.assertEqual("1", projects[0]["Satz Nr"])
        self.assertEqual("5,00", projects[0]["Satz"])
        self.assertEqual("2", projects[1]["Satz Nr"])
        self.assertEqual("9,65", projects[1]["Satz"])

    def test_collmex__Collmex__get_projects__2(self):
        """It returns project with budget set on creation."""
        import transaction

        import gocept.collmex.testing

        gocept.collmex.testing.create_project(title="Testprojekt", budget=50)
        transaction.commit()
        projects = self.collmex.get_projects()
        self.assertEqual("50,00", projects[0]["Budget"])

    def test_collmex__Collmex__get_projects__3(self):
        """It returns project with summed up cost for all activities."""
        import datetime

        import transaction

        import gocept.collmex.testing

        gocept.collmex.testing.create_project(title="Testprojekt", budget=50)
        gocept.collmex.testing.create_employee()
        # Default activity has a duration of 5.15h for 5€/h, i.e. costs 25.75€
        gocept.collmex.testing.create_activity(
            "Activity in test project",
            project_id="1",
            employee_id="1",
            date=datetime.date(2012, 1, 1),
        )
        transaction.commit()

        projects = self.collmex.get_projects()
        self.assertEqual("50,00", projects[0]["Budget"])
        self.assertEqual("25,75", projects[0]["Wert"])

    @pytest.mark.skip('Can only be tested with "collmex verein" testaccount.')
    def test_collmex__Collmex__get_members__1(self):
        """It returns all members."""

        # Unfortunately we cannot yet create members with the same
        # test credentials, as this is a special "collmex verein"
        # feature.

        import gocept.collmex.testing

        gocept.collmex.testing.create_member()
        members = self.collmex.get_members()
        self.assertEqual("Testmitglied", members[0]["Name"])
        self.assertEqual(1, len(members))

    @pytest.mark.skip('Can only be tested with "collmex verein" testaccount.')
    def test_collmex__Collmex__create_member__1(self):
        import transaction

        import gocept.collmex.model
        import gocept.collmex.testing

        collmex = gocept.collmex.testing.get_collmex()
        member = gocept.collmex.model.Member()
        member["Mitgliedsnummer"] = 10001
        member["Name"] = "Testmitglied"
        member["Firma"] = 1
        collmex.create(member)
        transaction.commit()
        assert "Testmitglied" in [mem["Name"] for mem in collmex.get_members()]

    @pytest.mark.skip('Can only be tested with "collmex verein" testaccount.')
    def test_collmex__Collmex__create_abo__1(self):
        import transaction

        import gocept.collmex.model
        import gocept.collmex.testing

        gocept.collmex.testing.create_member_product()
        transaction.commit()
        collmex = gocept.collmex.testing.get_collmex()
        prod = gocept.collmex.model.MemberProduct()
        prod["Mitglieds-Nr"] = 10001
        prod["Produkt Nr"] = "TEST2"
        prod["Firma"] = 1
        collmex.create(prod)
        transaction.commit()
        assert "Testmitglied" in [mem["Name"] for mem in collmex.get_members()]


class TestSystemIdentifier(unittest.TestCase):
    """Tests for the configurable system identifier (offline)."""

    def tearDown(self):
        import transaction

        transaction.abort()

    def make_collmex(self, system_identifier=None):
        import gocept.collmex.collmex

        if system_identifier is None:
            return gocept.collmex.collmex.Collmex("any", "any", "any", "any")
        return gocept.collmex.collmex.Collmex(
            "any", "any", "any", "any", system_identifier=system_identifier
        )

    def test_defaults_to_class_attribute(self):
        self.assertEqual(
            "gocept.collmex", self.make_collmex().system_identifier
        )

    def test_overrides_class_attribute(self):
        collmex = self.make_collmex(system_identifier="test-sync")
        self.assertEqual("test-sync", collmex.system_identifier)

    def test_too_long_identifier_raises_value_error(self):
        import gocept.collmex.collmex

        with self.assertRaises(ValueError):
            gocept.collmex.collmex.Collmex(
                "any",
                "any",
                "any",
                "any",
                system_identifier="x" * 21,
            )

    def test_maximum_length_is_accepted(self):
        collmex = self.make_collmex(system_identifier="x" * 20)
        self.assertEqual("x" * 20, collmex.system_identifier)

    def test_identifier_is_sent_with_queries(self):
        import csv
        import io

        import gocept.collmex.collmex

        collmex = self.make_collmex(system_identifier="test-sync")
        collmex._post = mock.Mock(return_value=[["MESSAGE", "S", "0", ""]])
        collmex.get_invoices()
        (data,) = collmex._post.call_args[0]
        [row] = csv.reader(
            io.StringIO(data), dialect=gocept.collmex.collmex.CollmexDialect
        )
        self.assertEqual(
            [
                "INVOICE_GET",
                "(NULL)",  # Rechnungsnummer
                "any",  # Firma Nr
                "(NULL)",  # Kunde Nr
                "(NULL)",  # Rechnungsdatum Von
                "(NULL)",  # Rechnungsdatum Bis
                "0",  # Nur ausgegebene
                "0",  # Rueckgabe-Format
                "(NULL)",  # Nur geaenderte
                "test-sync",  # Systemname
            ],
            row,
        )


class TestDateToCollmex(unittest.TestCase):
    """Tests for the D8 conversion in date_to_collmex() (offline)."""

    def test_null_passes_through(self):
        import gocept.collmex.collmex

        self.assertEqual(
            gocept.collmex.collmex.Collmex.NULL,
            gocept.collmex.collmex.date_to_collmex(
                gocept.collmex.collmex.Collmex.NULL
            ),
        )

    def test_date_is_converted(self):
        import datetime

        import gocept.collmex.collmex

        self.assertEqual(
            "20260123",
            gocept.collmex.collmex.date_to_collmex(datetime.date(2026, 1, 23)),
        )

    def test_datetime_is_converted(self):
        import datetime

        import gocept.collmex.collmex

        self.assertEqual(
            "20260123",
            gocept.collmex.collmex.date_to_collmex(
                datetime.datetime(2026, 1, 23, 12, 30)
            ),
        )

    def test_string_passes_through_unchanged(self):
        import gocept.collmex.collmex

        self.assertEqual(
            "20260123",
            gocept.collmex.collmex.date_to_collmex("20260123"),
        )


class TestLoginEscaping(unittest.TestCase):
    """Tests for the CSV escaping of the LOGIN row (offline)."""

    def make_collmex(self, username="any", password="any"):
        import gocept.collmex.collmex

        return gocept.collmex.collmex.Collmex("any", "any", username, password)

    def post(self, collmex):
        import io

        with (
            mock.patch(
                "gocept.collmex.utils.encode_multipart_formdata"
            ) as encode,
            mock.patch(
                "gocept.collmex.collmex.urllib.request.urlopen"
            ) as urlopen,
        ):
            encode.return_value = ("multipart/form-data; boundary=x", "")
            urlopen.return_value = io.BytesIO(b"MESSAGE;S;0;\r\n")
            collmex._post("DATA")
        (_, files) = encode.call_args[0]
        return files[0][2]

    def test_semicolons_in_credentials_do_not_break_csv(self):
        import csv
        import io

        import gocept.collmex.collmex

        collmex = self.make_collmex(username="us;er", password="pa;ss")
        data = self.post(collmex)
        reader = csv.reader(
            io.StringIO(data), dialect=gocept.collmex.collmex.CollmexDialect
        )
        login = next(reader)
        self.assertEqual(["LOGIN", "us;er", "pa;ss"], login)

    def test_quotes_in_credentials_are_escaped(self):
        import csv
        import io

        import gocept.collmex.collmex

        collmex = self.make_collmex(password='pa"ss')
        data = self.post(collmex)
        reader = csv.reader(
            io.StringIO(data), dialect=gocept.collmex.collmex.CollmexDialect
        )
        login = next(reader)
        self.assertEqual(["LOGIN", "any", 'pa"ss'], login)


class TestResponseAccess(unittest.TestCase):
    """Accessing Collmex' response: assigned IDs and raw rows (#31)."""

    def setUp(self):
        import gocept.collmex.testing

        gocept.collmex.testing.cleanup_collmex()

    def tearDown(self):
        import transaction

        transaction.abort()

    def make_collmex(self):
        import gocept.collmex.testing

        return gocept.collmex.testing.get_collmex()

    def test_new_object_ids_helper(self):
        import gocept.collmex.collmex

        self.assertEqual({}, gocept.collmex.collmex.new_object_ids([]))
        self.assertEqual(
            {"-10000": "20000"},
            gocept.collmex.collmex.new_object_ids(
                [["NEW_OBJECT_ID", "20000", "-10000", "1"]]
            ),
        )

    def test_last_response_is_empty_before_first_post(self):
        self.assertEqual([], self.make_collmex().last_response)

    def test_customer_without_id_gets_assigned_id_written_back(self):
        import transaction

        import gocept.collmex.model

        collmex = self.make_collmex()
        customer = gocept.collmex.model.Customer()
        customer["Firma"] = "Nummernvergabe"
        collmex.create(customer)
        transaction.commit()
        # A positive number was assigned, replacing the temporary one:
        assigned = customer["Kundennummer"]
        self.assertTrue(str(assigned).isdigit())
        [created] = collmex.get_customers(customer_id=assigned)
        self.assertEqual("Nummernvergabe", created["Firma"])

    def test_temporary_id_is_replaced_by_assigned_id(self):
        import transaction

        import gocept.collmex.collmex
        import gocept.collmex.model

        collmex = self.make_collmex()
        customer = gocept.collmex.model.Customer()
        customer["Kundennummer"] = -5
        customer["Firma"] = "Nummernvergabe"
        collmex.create(customer)
        transaction.commit()
        assigned = customer["Kundennummer"]
        self.assertTrue(str(assigned).isdigit())
        self.assertEqual(
            {"-5": assigned},
            gocept.collmex.collmex.new_object_ids(collmex.last_response),
        )

    def test_last_response_persists_until_next_write(self):
        import transaction

        import gocept.collmex.collmex
        import gocept.collmex.model

        collmex = self.make_collmex()
        customer = gocept.collmex.model.Customer()
        customer["Firma"] = "Erster"
        collmex.create(customer)
        transaction.commit()
        first_ids = gocept.collmex.collmex.new_object_ids(collmex.last_response)
        self.assertEqual(1, len(first_ids))

        # A transaction without writes does not touch the response:
        transaction.abort()
        transaction.commit()
        self.assertEqual(
            first_ids,
            gocept.collmex.collmex.new_object_ids(collmex.last_response),
        )

        # The next write does:
        customer = gocept.collmex.model.Customer()
        customer["Firma"] = "Zweiter"
        collmex.create(customer)
        transaction.commit()
        second_ids = gocept.collmex.collmex.new_object_ids(
            collmex.last_response
        )
        self.assertEqual(1, len(second_ids))
        self.assertNotEqual(list(first_ids.values()), list(second_ids.values()))

    def test_abort_does_not_write_back(self):
        import transaction

        import gocept.collmex.model

        collmex = self.make_collmex()
        customer = gocept.collmex.model.Customer()
        customer["Kundennummer"] = -5
        customer["Firma"] = "Nummernvergabe"
        collmex.create(customer)
        transaction.abort()
        self.assertEqual(-5, customer["Kundennummer"])
        self.assertEqual([], collmex.last_response)

    def test_failed_post_leaves_items_and_response_untouched(self):
        import transaction

        import gocept.collmex.collmex
        import gocept.collmex.model

        class Bogus(gocept.collmex.model.Model):
            satzart = "CMXBOGUS"
            fields = ("Satzart", "Kundennummer")

        collmex = self.make_collmex()
        item = Bogus()
        item["Kundennummer"] = -7
        collmex.create(item)
        with self.assertRaises(gocept.collmex.collmex.APIError):
            transaction.commit()
        self.assertEqual(-7, item["Kundennummer"])
        self.assertEqual([], collmex.last_response)

    def test_invoice_positions_get_assigned_number_written_back(self):
        import transaction

        import gocept.collmex.model
        import gocept.collmex.testing

        collmex = self.make_collmex()
        gocept.collmex.testing.create_customer(collmex)
        gocept.collmex.testing.create_product(collmex)
        items = []
        for position, text in enumerate(("Position 1", "Position 2"), start=1):
            item = gocept.collmex.model.InvoiceItem()
            item["Position"] = position
            item["Kunden-Nr"] = "10000"
            item["Produktnummer"] = "TEST"
            item["Menge"] = 1
            item["Rechnungstext"] = text
            item["Positionstyp"] = 0
            items.append(item)
        collmex.create_invoice(items)
        transaction.commit()
        # All positions of one invoice share the assigned number:
        numbers = {item["Rechnungsnummer"] for item in items}
        self.assertEqual(1, len(numbers))
        [number] = numbers
        self.assertTrue(number.isdigit())
        invoices = collmex.get_invoices(invoice_id=number)
        # The invoice is found under its assigned number, with both
        # positions. (Note: live Collmex repeats the last position's
        # Rechnungstext on all rows, so assert on the position numbers.)
        self.assertEqual({number}, {inv["Rechnungsnummer"] for inv in invoices})
        self.assertEqual(["1", "2"], [inv["Position"] for inv in invoices])

    def test_objects_created_together_get_distinct_temp_ids(self):
        # Regression: on a fresh connection, creating the data manager
        # used to reset the temp id counter after the first id had
        # already been handed out, so the second object got the same
        # temporary id as the first. As Collmex assigns the same
        # generated number to the same temporary number, the second
        # object would have silently replaced the first in Collmex.
        import transaction

        import gocept.collmex.model

        collmex = self.make_collmex()
        first = gocept.collmex.model.Customer()
        first["Firma"] = "Erster Kunde"
        collmex.create(first)
        second = gocept.collmex.model.Customer()
        second["Firma"] = "Zweiter Kunde"
        collmex.create(second)
        self.assertNotEqual(first["Kundennummer"], second["Kundennummer"])
        transaction.commit()
        # Both customers exist in Collmex, under distinct numbers:
        created = {
            cust["Firma"]: cust["Kundennummer"]
            for cust in collmex.get_customers()
            if cust["Firma"] in ("Erster Kunde", "Zweiter Kunde")
        }
        self.assertEqual(2, len(created))
        self.assertNotEqual(*created.values())
        self.assertEqual(str(first["Kundennummer"]), created["Erster Kunde"])
        self.assertEqual(str(second["Kundennummer"]), created["Zweiter Kunde"])

    def test_create_and_create_invoice_draw_distinct_temp_ids(self):
        # Regression guard: create() and create_invoice() share the
        # temp id counter of one transaction.
        import gocept.collmex.model

        collmex = self.make_collmex()
        customer = gocept.collmex.model.Customer()
        customer["Firma"] = "Kunde"
        collmex.create(customer)
        item = gocept.collmex.model.InvoiceItem()
        item["Position"] = 1
        item["Kunden-Nr"] = "10000"
        item["Produktnummer"] = "TEST"
        item["Menge"] = 1
        item["Rechnungstext"] = "Position 1"
        item["Positionstyp"] = 0
        collmex.create_invoice([item])
        self.assertNotEqual(customer["Kundennummer"], item["Rechnungsnummer"])

    def test_write_back_leaves_records_of_other_satzarten_alone(self):
        # Regression: the write-back used to match any registered item
        # by value, so a record that cannot carry a temporary number
        # (e.g. a product) was overwritten whenever its second field
        # happened to equal one of the transaction's temporary ids.
        import transaction

        import gocept.collmex.model

        collmex = self.make_collmex()
        product = gocept.collmex.model.Product()
        # A negative, numeric product number -- it looks exactly like
        # the temporary id the customer below will be given:
        product["Produktnummer"] = "-5"
        product["Bezeichnung"] = "Sonderprodukt"
        product["Produktart"] = 1
        product["Basismengeneinheit"] = "HR"
        collmex.create(product)
        customer = gocept.collmex.model.Customer()
        customer["Kundennummer"] = -5
        customer["Firma"] = "Nummernvergabe"
        collmex.create(customer)
        transaction.commit()
        # The customer's temporary number was replaced:
        self.assertTrue(str(customer["Kundennummer"]).isdigit())
        # ... the product's number was left alone:
        self.assertEqual("-5", product["Produktnummer"])
