{
    'name': 'HR Custom Module',
    'version': '1.0',
    'depends': ['hr_recruitment'],
    'author': 'You',
    'category': 'Human Resources',
    'summary': 'Adds full recruitment enhancement + evaluations',
    'data': [
        'security/security.xml',

        'security/ir.model.access.csv',

        # HR Job Form (Form 1)
        'views/job_views.xml',

        # Applicant Form (Forms 2,3,4 + eval tab)
        'views/applicant_views.xml',

        # Evaluation Screens (Form 5 + menu)
        'views/evaluation_views.xml',

        'views/website_templates.xml',
        'data/server_actions.xml',
        'views/interview_wizard_view.xml',
        'views/interview_action.xml',
        'views/applicant_button.xml',
    ],
    'installable': True,
    'application': True,
}
