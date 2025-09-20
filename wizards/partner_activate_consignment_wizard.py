# -*- coding: utf-8 -*-

from odoo import models, fields, api, _

class ConsignedPartnerActivateWizard(models.TransientModel):
    _name = 'consigned.partner.activate.wizard'
    _description = 'Wizard to Activate Consignment for Partners'

    def _default_partner_ids(self):
        active_ids = self.env['res.partner'].browse(self._context.get('active_ids'))
        return active_ids

    def action_activate_consignment(self):
        self.ensure_one()
        # Filter out partners that are already consignment customers
        partners_to_activate = self._default_partner_ids().filtered(lambda p: not p.is_consignment_customer)
        if partners_to_activate:
            partners_to_activate.write({'is_consignment_customer': True})
        
        return {'type': 'ir.actions.act_window_close'} 