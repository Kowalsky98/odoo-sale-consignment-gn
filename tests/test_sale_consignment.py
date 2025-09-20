import datetime

from odoo.tests.common import TransactionCase, tagged
from odoo.exceptions import UserError
from odoo import fields


@tagged('-at_install', 'post_install')
class TestSaleConsignment(TransactionCase):
    """Generic tests for the *sale_consignment_gn* module."""

    def setUp(self):
        super().setUp()
        env = self.env

        # Company / currency shortcut
        self.company = env.company
        self.currency = self.company.currency_id

        # Partner & pricelist -------------------------------------------------
        self.partner = env['res.partner'].create({
            'name': 'Test Consignment Customer',
        })

        self.pricelist = env['product.pricelist'].create({
            'name': 'Test Pricelist',
            'currency_id': self.currency.id,
        })
        # Assign pricelist to partner so it is auto-picked on orders
        self.partner.property_product_pricelist = self.pricelist.id

        # Product ------------------------------------------------------------
        self.product = env['product.product'].create({
            'name': 'Consignment Product',
            'type': 'product',
            'can_be_consigned': True,
            'list_price': 100.0,
            'consigned_default_commission_type': 'percentage',
            'consigned_default_commission_value': 10.0,  # 10 % by default
        })

        # Fixed price rule on pricelist (90.0 instead of 100.0)
        env['product.pricelist.item'].create({
            'pricelist_id': self.pricelist.id,
            'applied_on': '0_product_variant',
            'product_id': self.product.id,
            'compute_price': 'fixed',
            'fixed_price': 90.0,
            'base': 'list_price',
            'company_id': self.company.id,
        })

    # ---------------------------------------------------------------------
    # Helper
    # ---------------------------------------------------------------------
    def _create_order_with_line(self, qty=5, returned_qty=0):
        order = self.env['consigned.order'].create({
            'partner_id': self.partner.id,
        })
        # Note: product_pricelist_id will be set by compute method
        line_vals = {
            'order_id': order.id,
            'product_id': self.product.id,
            'quantity': qty,
            'returned_quantity': returned_qty,
        }
        self.env['consigned.order.line'].create(line_vals)
        # Flush to force computations (stored fields)
        self.env.flush_all()
        return order

    # ---------------------------------------------------------------------
    # Tests
    # ---------------------------------------------------------------------
    def test_product_default_commission_fields(self):
        """Product template stores default commission data"""
        template = self.product.product_tmpl_id
        self.assertTrue(template.can_be_consigned)
        self.assertEqual(template.consigned_default_commission_type, 'percentage')
        self.assertEqual(template.consigned_default_commission_value, 10.0)

    def test_commission_calculation(self):
        """The calculate_commission method works for both percentage and fixed"""
        Commission = self.env['consigned.commission']
        commission_perc = Commission.create({
            'partner_id': self.partner.id,
            'product_id': self.product.id,
            'company_id': self.company.id,
            'commission_type': 'percentage',
            'commission_value': 15.0,
        })
        commission_fixed = Commission.create({
            'partner_id': self.partner.id,
            'product_id': self.product.id,
            'company_id': self.company.id,
            'commission_type': 'fixed',
            'commission_value': 50.0,
        })

        self.assertAlmostEqual(commission_perc.calculate_commission(200.0), 30.0)
        self.assertAlmostEqual(commission_fixed.calculate_commission(200.0), 50.0)

    def test_order_line_computations(self):
        """Verify remaining qty, total price, commission and payable amounts."""
        order = self._create_order_with_line(qty=10, returned_qty=2)
        line = order.order_line_ids[:1]

        self.assertEqual(line.remaining_quantity, 8)
        self.assertAlmostEqual(line.unit_price, 90.0)
        self.assertAlmostEqual(line.total_price, 720.0)  # 90 * 8
        # Default commission (10%) should be automatically created & applied
        expected_commission = 72.0  # 10% of 720
        self.assertAlmostEqual(line.commission_amount, expected_commission)
        self.assertAlmostEqual(line.to_pay_amount, 720.0 - expected_commission)

    def test_order_workflow(self):
        """Confirm, then complete an order and check state changes & totals"""
        order = self._create_order_with_line()
        self.assertEqual(order.state, 'draft')
        # Confirm
        order.action_confirm()
        self.assertEqual(order.state, 'confirmed')
        # Done
        order.action_done()
        self.assertEqual(order.state, 'done')
        # Totals match line values
        line = order.order_line_ids[:1]
        self.assertAlmostEqual(order.total_price, line.to_pay_amount + line.commission_amount)
        self.assertAlmostEqual(order.total_commission_amount, line.commission_amount)

    def test_settlement_date_constraint(self):
        """Orders cannot have a past settlement date"""
        yesterday = fields.Date.to_string(datetime.date.today() - datetime.timedelta(days=1))
        with self.assertRaises(UserError):
            self.env['consigned.order'].create({
                'partner_id': self.partner.id,
                'settlement_date': yesterday,
            })

    def test_partner_consignment_flags(self):
        """Setting/inverting flags modifies configuration records correctly."""
        # Partner is not consignment customer yet
        self.assertFalse(self.partner.is_consignment_customer)
        # Activate flag
        self.partner.is_consignment_customer = True
        self.env.flush_all()
        self.assertTrue(self.partner.is_consignment_customer)
        # Setting sub-distributor should auto-check consignment customer
        self.partner.is_sub_distributor = True
        self.env.flush_all()
        self.assertTrue(self.partner.is_consignment_customer)
        self.assertTrue(self.partner.is_sub_distributor)
        # Deactivate consignment customer should also reset sub-distributor
        self.partner.is_consignment_customer = False
        self.env.flush_all()
        self.assertFalse(self.partner.is_consignment_customer)
        self.assertFalse(self.partner.is_sub_distributor) 