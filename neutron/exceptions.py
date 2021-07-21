from rest_framework.exceptions import APIException


class ProtectedObjectDeleteException(APIException):
    status_code = 409

    def __init__(self, deletion_object, error_message):
        blocking_objects_class_names = set()
        for blocking_object in error_message.args[1]:
            blocking_objects_class_names.add(
                blocking_object.__class__.__name__)

        self.detail = 'Cannot Delete {}: {}, {} objects are protected and ' \
                      'need to be deleted first.'.format(
                          deletion_object.__class__.__name__,
                          deletion_object.name,
                          blocking_objects_class_names)
