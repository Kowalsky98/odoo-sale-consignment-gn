from odoo import models, fields, api

class ResPartner(models.Model):
    _inherit = 'res.partner'
    
    config_consignment_ids = fields.One2many(
        'res.partner.config.consignment',
        'partner_id',
        string='Consignment Configurations'
    )

    is_consignment_customer = fields.Boolean(
        string='Is Consignment Customer',
        default=False,
        store=True,
        help="Check this box if the partner is a consignment customer.",
        compute='_compute_is_consignment_customer',
        inverse='_inverse_is_consignment_customer'
    )
    is_sub_distributor = fields.Boolean(
        string='Is Sub-Distributor',
        default=False,
        store=True,
        help="Check this box if the consignment customer is also a sub-distributor.",
        compute='_compute_is_consignment_customer',
        inverse='_inverse_is_sub_distributor'
    )

    # Consignment specific fields (non-stock)
    consignment_stock_ids = fields.One2many(
        'consigned.partner.stock',
        'partner_id',
        string='Consignment Stock' # This likely refers to a model in sale_consignment_gn, not actual stock.quant
    )

    consigned_commission_ids = fields.One2many(
        'consigned.commission',
        'partner_id',
        domain="[('company_id', '=', company_id)]",
        string='Consigned Commissions'
    )

    consignment_order_ids = fields.One2many(
        'consigned.order',
        'partner_id',
        string='Consignment Orders'
    )

    consignment_count = fields.Integer(
        string='Consignment Count',
        compute='_compute_consignment_count',
        help='Total quantity of consigned products for this partner'
    )
    
    ## COMPUTE FIELDS

    def _compute_consignment_count(self):
        for partner in self:
            partner.consignment_count = len(partner.consignment_order_ids)
    
    def _compute_is_consignment_customer(self):
        for partner in self:
            config = self._get_or_create_consignment_config()
            partner.is_consignment_customer = config.is_consignment_customer
            partner.is_sub_distributor = config.is_sub_distributor
            
    def _inverse_is_consignment_customer(self):
        for partner in self:
            config = self._get_or_create_consignment_config()
            config.is_consignment_customer = partner.is_consignment_customer

    def _inverse_is_sub_distributor(self):
        for partner in self:
            config = self._get_or_create_consignment_config()
            config.is_sub_distributor = partner.is_sub_distributor

    ## ACTIONS

    def action_view_consignment(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Consignments',
            'res_model': 'consigned.order',
            'view_mode': 'list,kanban,form',
            'domain': [('partner_id', '=', self.id)],
        }
        
    ## METHODS
    def _get_or_create_consignment_config(self):
        """
        Get or create the consignment configuration for the partner.
        """
        for partner in self:
            current_company = self.env.company
            config = self.env['res.partner.config.consignment'].search([('partner_id', '=', partner.id), ('company_id', '=', current_company.id)], limit=1)
            if not config:
                config = self.env['res.partner.config.consignment'].create({
                    'partner_id': partner.id,
                    'company_id': current_company.id,
                })
            return config
        
    @api.onchange('is_consignment_customer')
    def _onchange_is_consignment_customer(self):
        if not self.is_consignment_customer:
            self.is_sub_distributor = False
    
    @api.onchange('is_sub_distributor')
    def _onchange_is_sub_distributor(self):
        if self.is_sub_distributor:
            self.is_consignment_customer = True


class ResPartnerConfigConsignment(models.Model):
    _name = 'res.partner.config.consignment'
    _description = 'Consignment Partner Configuration'

    name = fields.Char(string='Name')
    partner_id = fields.Many2one(
        'res.partner',
        string='Partner'
    )
    company_id = fields.Many2one(
        'res.company',
        string='Company'
    )
    is_consignment_customer = fields.Boolean(
        string='Is Consignment Customer',
        default=False,
        help="Check this box if the partner is a consignment customer."
    )
    is_sub_distributor = fields.Boolean(
        string='Is Sub-Distributor',
        default=False,
        help="Check this box if the consignment customer is also a sub-distributor."
    )

    _sql_constraints = [
        ('unique_partner_consignment_for_company', 'unique(partner_id, company_id)', 'A partner can only have one consignment configuration for a company')
    ]
    
    def write(self, vals):
        if 'is_consignment_customer' in vals:
            if vals['is_consignment_customer']:
                vals = self._hook_active_consignment_partner(vals)
            else:
                vals = self._hook_inactive_consignment_partner(vals)

        return super(ResPartnerConfigConsignment, self).write(vals)

    def _hook_active_consignment_partner(self, vals):
        """
        Hook to manage the active consignment partner.
        """
        
        return vals
    
    def _hook_inactive_consignment_partner(self, vals):
        """
        Hook to manage the inactive consignment partner.
        """
        vals['is_sub_distributor'] = False
        vals['is_consignment_customer'] = False
        return vals