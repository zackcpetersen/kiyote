from django.core.mail import send_mail
from django.conf import settings

from rest_framework.response import Response


class EmailController:
    @staticmethod
    def send_email(subject, content, recipients):
        try:
            email_request = send_mail(subject, content,
                                      settings.DEFAULT_FROM_EMAIL,
                                      recipients,  # Must be a [LIST] of emails
                                      auth_user=settings.DEFAULT_FROM_EMAIL,
                                      auth_password=settings.EMAIL_HOST_PASSWORD)
            return email_request
        except Exception as e:
            return str(e)

    @staticmethod
    def create_rand_pass_content(user, password):
        # TODO update neutron.neutroninteractive.com to dynamic tenant url
        return 'Temporary password created for {} {}\n\nEmail: {}\n\nPassword: {}\n\nSign in at {}'.format(
            user.first_name, user.last_name, user.email, password, 'neutron.neutroninteractive.com')

    @staticmethod
    def create_account_creation_subject(email):
        return 'New Proton Account Created for {}'.format(email)

    @staticmethod
    def create_forgot_pass_subject(email):
        return 'Temporary Proton Password for {}'.format(email)
