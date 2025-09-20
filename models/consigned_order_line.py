# -*- coding: utf-8 -*-

from odoo import models, fields, api
import logging

_logger = logging.getLogger(__name__)

class ConsignedOrderLine(models.Model):
    _name = 'consigned.order.line'
    _description = 'Consigned Order Line'

    name = fields.Char(string='Name', compute='_compute_name')
    order_id = fields.Many2one('consigned.order', string='Order', required=True, ondelete='cascade')
    sequence = fields.Integer(string="Sequence", default=10)

    ## Related fields

    company_id = fields.Many2one('res.company', related='order_id.company_id', store=True, index=True, precompute=True)
    currency_id = fields.Many2one('res.currency', related='order_id.currency_id', store=True, precompute=True)
    partner_id = fields.Many2one('res.partner', related='order_id.partner_id', store=True, precompute=True)
    state = fields.Selection(related='order_id.state', store=True, precompute=True)
    settlement_date = fields.Date(related='order_id.settlement_date', index=True)

    ## Generic fields
    product_id = fields.Many2one('product.product', string='Product', required=True, domain="[('can_be_consigned', '=', True)]")
    # Tech field caching pricelist rule used for price & discount computation
    pricelist_item_id = fields.Many2one(
        comodel_name='product.pricelist.item',
        compute='_compute_pricelist_item_id')
    product_uom_id = fields.Many2one('uom.uom', related='product_id.uom_id', store=True, precompute=True)
    quantity = fields.Integer(string='Demand', required=True)
    returned_quantity = fields.Integer(string='Returned', default=0)
    remaining_quantity = fields.Integer(string='Remaining', compute='_compute_remaining_quantity', store=True)

    ## Commission fields
    commission_type = fields.Char(string='Commission Type')
    commission_value = fields.Float(string='Commission Value')
    commission_amount = fields.Float(string='Commission Amount', compute='_recalculate_commission', store=True)

    ## Pricing fields
    unit_price = fields.Float(string='Unit Price', compute='_compute_unit_price', store=True)
    total_price = fields.Float(string='Total Price', compute='_compute_total_price', store=True)
    to_pay_amount = fields.Float(string='To Pay', compute='_compute_to_pay_amount', store=True)

    """ Onchange methods """
    @api.onchange('product_id')
    def _onchange_product_id(self):
        """Update commission information when product changes."""
        if not self.product_id:
            return

        commission = self._get_or_create_commission()
        
        if commission:
            self.commission_type = commission.commission_type
            self.commission_value = commission.commission_value
            self.quantity = commission.product_qty

    """ Computed fields """
    @api.depends('total_price', 'commission_amount')
    def _compute_to_pay_amount(self):
        for line in self:
            line.to_pay_amount = line.total_price - line.commission_amount

    @api.depends('quantity', 'returned_quantity', 'unit_price')
    def _compute_total_price(self):
        for line in self:
            line.total_price = line.unit_price * line.remaining_quantity if line.remaining_quantity > 0 else 0


    @api.depends('quantity', 'returned_quantity')
    def _compute_remaining_quantity(self):
        for line in self:
            line.remaining_quantity = line.quantity - line.returned_quantity
            
    @api.depends('product_id', 'order_id.product_pricelist_id')
    def _compute_unit_price(self):
        for line in self:
            if not line.product_id or not line.order_id.product_pricelist_id:
                line.unit_price = 0.0
            else:
                line.unit_price = line._get_pricelist_price()
            
    @api.depends('product_id', 'product_uom_id', 'quantity')
    def _compute_pricelist_item_id(self):
        for line in self:
            if not line.product_id or not line.order_id.product_pricelist_id:
                line.pricelist_item_id = False
            else:
                line.pricelist_item_id = line.order_id.product_pricelist_id._get_product_rule(
                    line.product_id,
                    quantity=line.quantity or 1.0,
                    uom=line.product_uom_id,
                    date=line.order_id.date_order,
                )

    """ Methods """
    def _get_or_create_commission(self):
        """Find or create a commission record for the current product and partner."""
        self.ensure_one()
        Commission = self.env['consigned.commission']
        
        commission = Commission.search([
            ('product_id', '=', self.product_id.id), 
            ('partner_id', '=', self.partner_id.id),
            ('company_id', '=', self.company_id.id)
        ], limit=1)

        if not commission and self.product_id:
            try:
                commission = Commission.create({
                    'product_id': self.product_id.id,
                    'company_id': self.company_id.id,
                    'partner_id': self.partner_id.id,
                    'product_qty': self.quantity,
                    'commission_type': self.product_id.consigned_default_commission_type,
                    'commission_value': self.product_id.consigned_default_commission_value
                })
            except Exception as e:
                # Log error but don't interrupt the UI flow
                _logger.exception("Failed to create default commission: %s", e)
        return commission
    
    def _get_pricelist_price(self):
        """Compute the price given by the pricelist for the given line information.

        :return: the product sales price in the order currency (without taxes)
        :rtype: float
        """
        self.ensure_one()
        self.product_id.ensure_one()

        price = self.pricelist_item_id._compute_price(
            product=self.product_id,
            quantity=self.quantity or 1.0,
            uom=self.product_uom_id,
            date=self.order_id.date_order,
            currency=self.currency_id,
        )

        return price

    @api.depends('product_id', 'commission_value', 'total_price')
    def _recalculate_commission(self):
        """Recalculate the commission for the current line."""
        for line in self:
            line.commission_amount = line._get_or_create_commission().calculate_commission(line.total_price)
        
    def _compute_name(self):
        for line in self:
            line.name = f'{line.product_id.name} x {line.quantity}'


