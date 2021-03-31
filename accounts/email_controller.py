from django.core.mail import send_mail


class EmailController:
    @staticmethod
    def send_email(subject, content, recipients):
        send_mail(subject, content,
                  'dev@neutroninteractive.com',
                  recipients,  # Must be a [LIST] of emails
                  auth_user='dev@neutroninteractive.com',
                  auth_password='p4c0t4c0')

    @staticmethod
    def create_rand_pass_content(user, password):
        return 'Temporary password created for {} {}\n\nEmail: {}\n\nPassword: {}'.format(
            user.first_name, user.last_name, user.email, password)

    @staticmethod
    def create_account_creation_subject(email):
        return 'New Proton Account Created for {}'.format(email)

    @staticmethod
    def create_forgot_pass_subject(email):
        return 'Temporary Proton Password for {}'.format(email)
