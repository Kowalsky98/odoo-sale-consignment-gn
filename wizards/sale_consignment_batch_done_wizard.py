from odoo import models, fields, api, _


class SaleConsignmentBatchDoneWizard(models.TransientModel):
    _name = 'sale.consignment.batch.done.wizard'
    _description = 'Sale Consignment Batch Done Wizard'
    
    def execute(self):
        orders = self.env['consigned.order'].browse(self._context.get('active_ids'))

        for order in orders:
            order.action_done()

