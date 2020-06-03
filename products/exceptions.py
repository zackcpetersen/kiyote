class EducationProductAreaOfInterestException(Exception):
    def __init__(self, product, area_of_interest):
        self.product = product
        self.area_of_interest = area_of_interest

    def __str__(self):
        return 'Product {} does not have Area of Interest {}'.format(
            self.product, self.area_of_interest)


class EducationProductDegreeLevelException(Exception):
    def __init__(self, product, degree_level):
        self.product = product
        self.degree_level = degree_level

    def __str__(self):
        return 'Product {} does not have Degree Level {}'.format(
            self.product, self.degree_level)
