from odoo import models, fields, api, Command

class PartnerConsignmentCommissionCreateWizard(models.TransientModel):
    _name = 'partner.consignment.commission.create.wizard'
    _description = 'Partner Consignment Commission Create Wizard'

    lines = fields.One2many('partner.consignment.commission.create.wizard.line', 'wizard_id', string='Lines')

    def create_commission(self):
        partner_ids = self.env['res.partner'].browse(self._context.get('active_ids'))
        filtered_partner_ids = partner_ids.filtered(lambda p: p.is_consignment_customer)
        
        for partner in filtered_partner_ids:
            for line in self.lines:
                consigned_commission = self.env['consigned.commission'].search([('partner_id', '=', partner.id), ('product_id', '=', line.product_id.id)], limit=1)
                if consigned_commission:
                    consigned_commission.write({
                        'commission_type': line.commission_type,
                        'commission_value': line.commission_value,
                        'product_qty': line.product_qty
                    })
                else:
                    self.env['consigned.commission'].create({
                        'partner_id': partner.id,
                        'product_id': line.product_id.id,
                        'commission_type': line.commission_type,
                        'commission_value': line.commission_value,
                        'product_qty': line.product_qty
                    })

class PartnerConsignmentCommissionCreateWizardLine(models.TransientModel):
    _name = 'partner.consignment.commission.create.wizard.line'
    _description = 'Partner Consignment Commission Create Wizard Line'
    
    wizard_id = fields.Many2one('partner.consignment.commission.create.wizard', string='Wizard')
    product_id = fields.Many2one('product.product', string='Product', domain="[('can_be_consigned', '=', True)]")
    commission_type = fields.Selection(
        [('percentage', 'Percentage'), ('fixed', 'Fixed')], string='Commission Type', default='percentage')
    commission_value = fields.Float(string='Commission Value', default=0.0)
    product_qty = fields.Float(string='Product Quantity', default=1.0)
