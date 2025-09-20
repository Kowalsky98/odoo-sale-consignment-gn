# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import UserError

ORDER_STATE = [
    ('draft', 'Draft'),
    ('confirmed', 'Confirmed'),
    ('done', 'Done'),
    ('cancel', 'Cancel')
]

class ConsignedOrder(models.Model):
    _name = 'consigned.order'
    _description = 'Consigned Order'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'name desc'
    
    # generic fields
    name = fields.Char(
        string='Reference',
        required=True,
        copy=False,
        readonly=True,
        default=lambda self: 'New',
        tracking=True
    )

    state = fields.Selection(
        ORDER_STATE,
        string='Status',
        default='draft',
        tracking=True
    )

    company_id = fields.Many2one(
        'res.company',
        string='Company',
        required=True,
        default=lambda self: self.env.company
    )
    partner_id = fields.Many2one(
        'res.partner',
        string='Customer',
        required=True,
        tracking=True
    )

    settlement_date = fields.Date(
        string='Settlement Date',
        tracking=True
    )
    
    date_order = fields.Date(
        string='Order Date',
        default=fields.Date.today,
        tracking=True
    )

    @api.constrains('settlement_date')
    def _check_settlement_date(self):
        for order in self:
            if order.settlement_date and order.settlement_date < fields.Date.today():
                raise UserError(_('Settlement date cannot be in the past.'))

    ## Currency
    currency_id = fields.Many2one(
        'res.currency',
        string='Currency',
        required=True,
        compute='_compute_currency_id',
        store=True,
        default=lambda self: self.env.company.currency_id)

    total_price = fields.Monetary(
        string='Total Price',
        compute='_compute_total_price',
        currency_field='currency_id'
    )
    
    total_commission_amount = fields.Monetary(
        string='Total Commission Amount',
        compute='_compute_total_commission_amount',
        currency_field='currency_id'
    )

    # Logic fields
    order_line_ids = fields.One2many(
        'consigned.order.line',
        'order_id',
        string='Order Lines'
    )
    
    product_pricelist_id = fields.Many2one(
        'product.pricelist',
        string='Pricelist',
        compute='_compute_product_pricelist_id',
        store=True,
        readonly=False,
    )

    """ Computed fields """

    @api.depends('order_line_ids')
    def _compute_total_price(self):
        for order in self:
            order.total_price = sum(line.to_pay_amount for line in order.order_line_ids)

    @api.depends('order_line_ids')
    def _compute_total_commission_amount(self):
        for order in self:
            order.total_commission_amount = sum(line.commission_amount for line in order.order_line_ids)

    @api.depends('partner_id', 'company_id')
    def _compute_product_pricelist_id(self):
        for order in self:
            if order.state != 'draft':
                continue
            if not order.partner_id:
                order.product_pricelist_id = False
                continue
            order = order.with_company(order.company_id)
            order.product_pricelist_id = order.partner_id.property_product_pricelist
            
    @api.constrains('product_pricelist_id', 'company_id')
    def _compute_currency_id(self):
        for order in self:
            order.currency_id = ( order.product_pricelist_id.currency_id or order.company_id.currency_id )

    ## Configuration

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', _('New')) == _('New'):
                seq = self.env['ir.sequence'].next_by_code('consigned.order')
                if not seq:
                    seq = self.env['ir.sequence'].sudo().create({
                        'name': 'Consigned Order',
                        'code': 'consigned.order',
                        'prefix': 'CO/%(year)s/',
                        'padding': 5,
                    }).next_by_code('consigned.order')
                vals['name'] = seq
        return super(ConsignedOrder, self).create(vals_list)

    
    """ Actions """

    def action_recalculate_commission(self):
        self.ensure_one()
        for line in self.order_line_ids:
            line._recalculate_commission()
        self._compute_total_price()
        self._compute_total_commission_amount()
        return True

    @api.depends('state', 'order_line_ids')
    def action_confirm(self):
        """
            This method is used to confirm the order.
            It is called by the action_confirm method.
            Please, don't inherit this method.
            Override the _on_actions_confirm method instead.
        """
        if not self.order_line_ids or self.state != 'draft':
            return False
        self._on_actions_confirm()
        self.state = 'confirmed'
        self._on_actions_confirm_post()
        return True

    def action_done(self):
        """
            This method is used to set the order to done.
            It is called by the action_done method.
            Please, don't inherit this method.
            Override the _on_actions_done method instead.
        """
        if self.state != 'confirmed':
            return False
        self._on_actions_done()
        self.state = 'done'
        self._on_actions_done_post()
        return True

    def action_cancel(self):
        """
            This method is used to cancel the order.
            It is called by the action_cancel method.
            Please, don't inherit this method.
            Override the _on_actions_cancel method instead.
        """
        self._on_actions_cancel()
        self.state = 'cancel'
        return True
    
    ## Hooks
    
    def _on_actions_confirm(self):
        """
            This hook is used to execute actions when the order is confirmed.
            It is called by the action_confirm method.
            Please, don't override this method.
            If you need to add actions, use the _on_actions_confirm_post method.
        """
        pass

    def _on_actions_confirm_post(self):
        """
            This hook is used to execute actions after the order is confirmed.
            It is called by the action_confirm method.
        """
        pass

    def _on_actions_done(self):
        """
            This hook is used to execute actions when the order is done.
            It is called by the action_done method.
        """
        pass

    def _on_actions_done_post(self):
        """
            This hook is used to execute actions after the order is done.
            It is called by the action_done method.
        """
        pass

    def _on_actions_cancel(self):
        """
            This hook is used to execute actions when the order is cancelled.
            It is called by the action_cancel method.
        """
        pass

    def _on_actions_cancel_post(self):
        """
            This hook is used to execute actions after the order is cancelled.
            It is called by the action_cancel method.
        """
        pass
