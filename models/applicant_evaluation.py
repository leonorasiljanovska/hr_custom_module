from odoo import models, fields, api
from odoo.exceptions import ValidationError

class HrApplicantEvaluation(models.Model):
    _name = 'hr.applicant.evaluation'
    _description = 'Applicant Evaluation'

    applicant_id = fields.Many2one(
        'hr.applicant',
        string="Applicant",
        ondelete="cascade",
        required=True,
    )
    job_id = fields.Many2one(
        'hr.job',
        string="Position",
        related='applicant_id.job_id',
        store=True,
        readonly=True,
    )

    evaluator_id = fields.Many2one(
        'res.users',
        string="Evaluator",
        default=lambda self: self.env.user,
    )

    interview_date = fields.Date(string="Interview Date")

    technical_score = fields.Integer(string="Technical Skills", required=True)
    communication_score = fields.Integer(string="Communication Skills", required=True)
    culture_fit_score = fields.Integer(string="Culture Fit", required=True)

    total_score = fields.Float(string="Total Score", compute="_compute_total_score", store=True)

    final_decision = fields.Selection(
        [
            ('accepted', 'Accepted'),
            ('rejected', 'Rejected'),
            ('hold', 'On Hold'),
        ],
        string="Final Decision",
        required=True,
    )

    currency_id = fields.Many2one(
        'res.currency',
        string="Currency",
        default=lambda self: self.env.company.currency_id.id,
    )
    expected_salary = fields.Monetary(
        string="Expected Salary",
        currency_field='currency_id',
    )

    start_date = fields.Date(string="Proposed Start Date")

    comment = fields.Text(string="Interviewer Comment")

    @api.depends('technical_score', 'communication_score', 'culture_fit_score')
    def _compute_total_score(self):
        for rec in self:
            rec.total_score = (rec.technical_score + rec.communication_score + rec.culture_fit_score) / 3.0

    @api.constrains('technical_score', 'communication_score', 'culture_fit_score')
    def _check_scores(self):
        for rec in self:
            for field_name in ('technical_score', 'communication_score', 'culture_fit_score'):
                val = getattr(rec, field_name)
                if val is None:
                    continue
                if val < 0 or val > 10:
                    raise ValidationError('%s must be between 0 and 10' % field_name.replace('_', ' ').title())

    @api.model
    def create(self, vals):
        rec = super().create(vals)
        status_map = {
            'accepted': 'accepted',
            'rejected': 'rejected',
            'hold': 'under_review',
        }
        if rec.final_decision:
            try:
                rec.applicant_id.sudo().write({'application_status_custom': status_map.get(rec.final_decision, 'under_review')})
            except Exception:
                _logger.exception('Failed to write application_status_custom on create')

        try:
            rec.applicant_id.sudo().write({
                'cv_score': rec.technical_score or 0,
                'portfolio_score': rec.communication_score or 0,
            })
            rec.applicant_id._update_status_from_evaluations()
        except Exception:
            _logger.exception('Failed to copy evaluation scores to applicant on create')
        return rec

    def write(self, vals):
        res = super().write(vals)
        status_map = {
            'accepted': 'accepted',
            'rejected': 'rejected',
            'hold': 'under_review',
        }
        for rec in self:
            try:
                if rec.final_decision:
                    try:
                        rec.applicant_id.sudo().write({'application_status_custom': status_map.get(rec.final_decision, 'under_review')})
                    except Exception:
                        _logger.exception('Failed to write application_status_custom on write')
                rec.applicant_id.sudo().write({
                    'cv_score': rec.technical_score or 0,
                    'portfolio_score': rec.communication_score or 0,
                })
                rec.applicant_id._update_status_from_evaluations()
            except Exception:
                _logger.exception('Failed to sync evaluation to applicant on write')
        return res

    @api.onchange('final_decision')
    def _onchange_final_decision(self):
        """When final decision changes in the form, update applicant status immediately.
        This runs on the onchange RPC so it will write to the DB as soon as the field is changed in the UI.
        """
        status_map = {
            'accepted': 'accepted',
            'rejected': 'rejected',
            'hold': 'under_review',
        }
        if self.final_decision and self.applicant_id:
            try:
                try:
                    self.applicant_id.sudo().write({'application_status_custom': status_map.get(self.final_decision, 'under_review')})
                except Exception:
                    _logger.exception('Failed to write application_status_custom on onchange')
                self.applicant_id.sudo().write({
                    'cv_score': self.technical_score or 0,
                    'portfolio_score': self.communication_score or 0,
                })
            except Exception:
                _logger.exception('Error during onchange final_decision')
