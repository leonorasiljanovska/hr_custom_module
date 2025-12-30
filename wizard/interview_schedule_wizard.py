from odoo import models, fields
from datetime import timedelta

class InterviewScheduleWizard(models.TransientModel):
    _name = "hr.interview.schedule.wizard"
    _description = "Schedule Interview"

    applicant_id = fields.Many2one("hr.applicant", required=True)
    job_id = fields.Many2one(related="applicant_id.job_id", readonly=True)
    date = fields.Datetime("Interview Time", required=True)
    interview_type = fields.Selection([
        ('online', 'Online'),
        ('onsite', 'Onsite'),
    ], required=True)
    location = fields.Char("Location / Meeting Link")
    interviewer_ids = fields.Many2many("res.users", string="Interviewers")
    notes = fields.Text()

    def action_schedule(self):
        self.ensure_one()
        applicant = self.applicant_id

        start = self.date
        stop = self.date + timedelta(hours=1)

        partner_ids = []
        if applicant.partner_id:
            partner_ids.append(applicant.partner_id.id)
        partner_ids += [
            u.partner_id.id for u in self.interviewer_ids if u.partner_id
        ]

        event_vals = {
            "name": f"Interview - {applicant.partner_name or applicant.name}",
            "start": start,
            "stop": stop,
            "location": self.location,
            "description": self.notes,
        }
        if partner_ids:
            event_vals["partner_ids"] = [(6, 0, partner_ids)]

        event = self.env["calendar.event"].sudo().create(event_vals)

        if event:
            applicant.meeting_ids = [(4, event.id)]

        return {"type": "ir.actions.act_window_close"}
    
