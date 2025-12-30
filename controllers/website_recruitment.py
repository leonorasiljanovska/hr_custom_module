from odoo import http
from odoo.http import request
import base64
import logging

_logger = logging.getLogger(__name__)

class WebsiteRecruitment(http.Controller):

    @http.route(['/jobs/apply'], type="http", auth="public", website=True)
    def job_apply_form(self, **kwargs):
        jobs = request.env['hr.job'].sudo().search([])
        return request.render("hr_custom_module.job_apply_template", {
            "jobs": jobs
        })

    @http.route(['/jobs/apply/submit'], type="http", auth="public", website=True, csrf=True)
    def job_apply_submit(self, **post):
        files = request.httprequest.files
        resume = files.get('resume')

        job_id_raw = post.get("job_id")
        if not job_id_raw:
            return request.render("hr_custom_module.job_apply_error", {'error': 'Please select a job.'})
        try:
            job_id = int(job_id_raw)
        except Exception:
            return request.render("hr_custom_module.job_apply_error", {'error': 'Invalid job selected.'})

        job = request.env['hr.job'].sudo().browse(job_id)
        if not job.exists():
            return request.render("hr_custom_module.job_apply_error", {'error': 'Selected job does not exist.'})

        applicant_vals = {
            "name": post.get("name"),
            "partner_name": post.get("name"),
            "email_from": post.get("email"),
            "partner_phone": post.get("phone"),
            "job_id": job.id,
            "city": post.get("city"),
            "years_experience": post.get("years_experience"),
            "linkedin_url": post.get("linkedin") or post.get('linkedin_url'),
            "portfolio_url": post.get("portfolio"),
            "extra_notes": post.get("notes"),
            "motivation_letter": post.get("motivation"),
        }

        data_b64 = None
        try:
            if resume:
                file_data = resume.read()
                data_b64 = base64.b64encode(file_data).decode('utf-8')
                applicant_vals['resume'] = data_b64
                applicant_vals['resume_filename'] = getattr(resume, 'filename', None)

            applicant = request.env["hr.applicant"].sudo().create(applicant_vals)

            if resume and data_b64:
                request.env['ir.attachment'].sudo().create({
                    'name': applicant_vals.get('resume_filename') or ('resume_%s' % applicant.id),
                    'type': 'binary',
                    'datas': data_b64,
                    'res_model': 'hr.applicant',
                    'res_id': applicant.id,
                })
        except Exception:
            _logger.exception('Error creating applicant from website form')
            return request.render('hr_custom_module.job_apply_error', {'error': 'An unexpected error occurred while submitting your application. Please try again later.'})

        return request.render("hr_custom_module.job_apply_success")

    @http.route(['/application/status'], type='http', auth='public', website=True, methods=['GET','POST'], csrf=True)
    def application_status(self, **post):
        if request.httprequest.method == 'POST':
            email = post.get('email')
            name = post.get('name')
            domain = []
            if email:
                domain.append(('email_from', 'ilike', email))
            if name:
                domain.append(('name', 'ilike', name))

            applicants = request.env['hr.applicant'].sudo().search(domain, limit=50)
            results = []
            for app in applicants:
                attach = request.env['ir.attachment'].sudo().search([('res_model', '=', 'hr.applicant'), ('res_id', '=', app.id)], limit=1)
                results.append({'app': app, 'attachment': attach})

            return request.render('hr_custom_module.application_status_results', {'results': results})

        return request.render('hr_custom_module.application_status_form')
