from odoo import models, fields, api, _

class SaleConsignmentBatchConfirmWizard(models.TransientModel):
    _name = 'sale.consignment.batch.confirm.wizard'
    _description = 'Sale Consignment Batch Confirm Wizard'

    def execute(self):
        orders = self.env['consigned.order'].browse(self._context.get('active_ids'))

        for order in orders:
            order.action_confirm()

