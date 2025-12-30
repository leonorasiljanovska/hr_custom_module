from odoo import models, fields

class HrJob(models.Model):
    _inherit = 'hr.job'

    employment_type = fields.Selection(
        [
            ('full_time', 'Full-time'),
            ('part_time', 'Part-time'),
            ('internship', 'Internship'),
            ('contract', 'Contract'),
        ],
        string="Employment Type",
    )
    
    location = fields.Char(string="Location")
    application_email = fields.Char(string="Application Email")
    application_deadline = fields.Date(string="Application Deadline")
    qualifications = fields.Text(string="Required Qualifications")
    responsibilities = fields.Text(string="Responsibilities")
    hr_responsible_id = fields.Many2one(
        'res.users',
        string="HR Responsible",
        default=lambda self: self.env.user,
    )

    
