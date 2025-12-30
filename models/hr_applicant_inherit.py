from odoo import models, fields
import logging

_logger = logging.getLogger(__name__)

class HrApplicant(models.Model):
    _inherit = 'hr.applicant'


    city = fields.Char(string="City")
    years_experience = fields.Integer(string="Years of Experience")
    linkedin_url = fields.Char(string="LinkedIn Profile")
    portfolio_url = fields.Char(string="Portfolio URL")
    extra_notes = fields.Text(string="Additional Notes")

   
    cv_score = fields.Integer(string="CV Score")
    portfolio_score = fields.Integer(string="Portfolio Score")
    hr_internal_notes = fields.Text(string="Internal Notes")
    rejection_reason = fields.Text(string="Rejection Reason")


    interview_type = fields.Selection(
        [
            ('online', 'Online'),
            ('onsite', 'On-site'),
        ],
        string="Interview Type",
    )

    interview_location = fields.Char(
        string="Interview Location / Link"
    )

    interviewer_ids = fields.Many2many(
        'res.users',
        string="Interviewers"
    )

    interview_datetime = fields.Datetime(string="Interview Date/Time")


    evaluation_ids = fields.One2many(
        'hr.applicant.evaluation',
        'applicant_id',
        string="Evaluations"
    )


    resume = fields.Binary(string="Resume", attachment=True)
    resume_filename = fields.Char(string="Resume Filename")
    motivation_letter = fields.Text(string="Motivation Letter")

    application_status = fields.Selection(
        [
            ('applied', 'Applied'),
            ('under_review', 'Under Review'),
            ('ongoing', 'Ongoing'),
            ('interview', 'Interview Scheduled'),
            ('accepted', 'Accepted'),
            ('rejected', 'Rejected'),
        ],
        string="Application Status",
        default='applied',
        required=True,
    )

    latest_evaluation_total = fields.Float(string='Latest Evaluation Total', compute='_compute_evaluation_summary', store=True)
    average_evaluation_total = fields.Float(string='Average Evaluation Total', compute='_compute_evaluation_summary', store=True)

    application_status_custom = fields.Selection([
        ('applied', 'Applied'),
        ('under_review', 'Under Review'),
        ('interview', 'Interview Scheduled'),
        ('accepted', 'Accepted'),
        ('rejected', 'Rejected'),
    ], string='Application Status (stored)', default='applied', store=True)

    def _compute_evaluation_summary(self):
        for rec in self:
            evals = rec.evaluation_ids.sorted(key=lambda e: (e.create_date or False))
            if evals:
                totals = [e.total_score for e in evals]
                rec.latest_evaluation_total = totals[-1]
                rec.average_evaluation_total = sum(totals) / len(totals)
            else:
                rec.latest_evaluation_total = 0.0
                rec.average_evaluation_total = 0.0

    def _update_status_from_evaluations(self):
        """Set application_status_custom based on existing evaluation decisions.
        Priority: accepted > interview (if scheduled) > rejected (if all evaluations rejected) > under_review (if evaluations exist) > applied
        """
        for app in self:
            evals = app.sudo().evaluation_ids
            new_status = None
            if not evals:
                new_status = 'applied'
            elif evals.filtered(lambda e: e.final_decision == 'accepted'):
                new_status = 'accepted'
            elif app.interview_datetime or app.interviewer_ids:
                new_status = 'interview'
            elif evals and all(e.final_decision == 'rejected' for e in evals if e.final_decision):
                if any(e.final_decision for e in evals):
                    new_status = 'rejected'
                else:
                    new_status = 'under_review'
            else:
                new_status = 'under_review'

            if new_status and app.application_status_custom != new_status:
                try:
                    app.sudo().write({'application_status_custom': new_status})
                except Exception:
                    _logger.exception('Failed to update application_status_custom for applicant %s to %s', getattr(app, 'id', False), new_status)

    def action_recompute_status(self):
        """UI button / record method: recompute status for this record."""
        for rec in self:
            rec._update_status_from_evaluations()
        return True

    def action_mass_recompute_status(self):
        """Server action callable method to recompute status for selected records."""
        for rec in self:
            rec._update_status_from_evaluations()
        return True

    def write(self, vals):
        if 'application_status_custom' in vals:
            status = vals.get('application_status_custom')
            allowed = [s[0] for s in self._fields['application_status'].selection]
            fallback_map = {
                'hired': 'accepted',
                'refused': 'rejected',
                'archived': 'applied',
                'on_hold': 'under_review',
                'ongoing': 'under_review',
            }
            if status in allowed:
                vals['application_status'] = status
            elif status in fallback_map:
                vals['application_status'] = fallback_map[status]
            res = super().write(vals)
            return res

        res = super().write(vals)
        try:
            self._update_status_from_evaluations()
        except Exception:
            _logger.exception('Failed to update status from evaluations during write')
        return res

    def create(self, vals):
        if 'application_status_custom' in vals:
            status = vals.get('application_status_custom')
            allowed = [s[0] for s in self._fields['application_status'].selection]
            fallback_map = {
                'hired': 'accepted',
                'refused': 'rejected',
                'archived': 'applied',
                'on_hold': 'under_review',
                'ongoing': 'under_review',
            }
            if status in allowed:
                vals['application_status'] = status
            elif status in fallback_map:
                vals['application_status'] = fallback_map[status]

        rec = super().create(vals)
        if 'application_status_custom' not in vals:
            try:
                rec._update_status_from_evaluations()
            except Exception:
                _logger.exception('Failed to update status from evaluations during create')

        try:
            if not rec.application_status_custom and rec.application_status:
                rec.sudo().write({'application_status_custom': rec.application_status})
        except Exception:
            pass
        return rec
