# -*- coding: utf-8 -*-
from odoo import models, fields, _
from odoo.exceptions import UserError


class ConsignedReportWizard(models.TransientModel):
    _name = 'consigned.report.wizard'
    _description = 'Consigned Report Wizard'
    _res_name = 'settlement_date'

    settlement_date = fields.Date('Settlement Date', required=True)
    partner_ids = fields.Many2many('res.partner', string='Partner', domain="[('is_consignment_customer', '=', True)]")
    product_ids = fields.Many2many('product.product', string='Product', domain="[('can_be_consigned', '=', True)]")

    def print_report(self):
        self.ensure_one()

        # Preparar datos para el reporte
        data = {
            'settlement_date': self.settlement_date,
            'state': 'confirmed',
            'partner_ids': self.partner_ids.ids if self.partner_ids else [],
            'product_ids': self.product_ids.ids if self.product_ids else [],
        }
        # Verificar si hay órdenes para esta fecha
        orders = self.env['consigned.order'].search_count([
            ('settlement_date', '=', self.settlement_date),
            ('state', '=', 'confirmed')
        ])

        if not orders:
            # Mostrar advertencia si no hay órdenes
            raise UserError(_("No se encontraron órdenes de consignación para la fecha %s") % self.settlement_date)
        # Obtener la acción del reporte
        report_action = self.env.ref('sale_consignment_gn.action_report_consignment_partner_stock').report_action([], data=data)

        return report_action
