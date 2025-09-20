from odoo import models, fields, api, Command, _
from odoo.exceptions import UserError

class SaleConsignmentBatchCreateOrderWizard(models.TransientModel):
    _name = 'sale.consignment.batch.create.order.wizard'
    _description = 'Sale Consignment Batch Create Order Wizard on Sale Order'
    
    settlement_date = fields.Date(string='Settlement Date', required=True)
    product_ids = fields.Many2many('product.product', string='Products', required=True, domain="[('can_be_consigned', '=', True)]")

    def action_create_orders(self):
        partner_ids = self._get_partner_ids()

        if not partner_ids:
            raise UserError(_('No consignment customers selected'))

        if not self.product_ids:
            raise UserError(_('No products selected'))

        for partner in partner_ids:
            order_lines = []
            for product in self.product_ids:
                line = self._get_order_line_values(partner, product)
                order_lines.append(Command.create(line))
            order = self.env['consigned.order'].create({
                'partner_id': partner.id,
                'date_order': self.settlement_date,
                'settlement_date': self.settlement_date,
                'order_line_ids': order_lines
            })

    def _get_partner_ids(self):
        partner_ids = self.env['res.partner'].browse(self.env.context.get('active_ids'))
        if not partner_ids:
            partner_ids = self.env['res.partner'].search([('is_consignment_customer', '=', True)])

        filtered_partner_ids = partner_ids.filtered(lambda p: p.is_consignment_customer)
        return filtered_partner_ids

    def _get_order_line_values(self, partner, product):
        return {
            'product_id': product.id,
            'quantity': 1,
        }

