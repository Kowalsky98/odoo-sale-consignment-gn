# -*- coding: utf-8 -*-

from odoo import api, fields, models, _

class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    module_sale_consignment_gn_stock = fields.Boolean(
        string="Manage Consignment Stock",
        help="This installs the sale_consignment_gn_stock module which handles physical stock for consignment."
    )

    module_sale_consignment_gn_account = fields.Boolean(
        string="Manage Consignment Account",
        help="This installs the sale_consignment_gn_account module which handles consignment accounting."
    )

    module_sale_consignment_recurrent = fields.Boolean(
        string="Manage Consignment Recurrent",
        help="This installs the sale_consignment_recurrent module which handles consignment recurrent."
    )