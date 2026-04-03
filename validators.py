class PRValidator:
    def __init__(self, title_length_limit=50, description_length_limit=200, required_reviewers=None, required_labels=None):
        self.title_length_limit = title_length_limit
        self.description_length_limit = description_length_limit
        self.required_reviewers = required_reviewers if required_reviewers else []
        self.required_labels = required_labels if required_labels else []

    def validate(self, pr_title, pr_description, pr_reviewers, pr_labels):
        errors = []

        if len(pr_title) > self.title_length_limit:
            errors.append(f'Title exceeds {self.title_length_limit} characters.')

        if len(pr_description) > self.description_length_limit:
            errors.append(f'Description exceeds {self.description_length_limit} characters.')

        missing_reviewers = [reviewer for reviewer in self.required_reviewers if reviewer not in pr_reviewers]
        if missing_reviewers:
            errors.append(f'Missing required reviewers: {", ".join(missing_reviewers)}.')

        missing_labels = [label for label in self.required_labels if label not in pr_labels]
        if missing_labels:
            errors.append(f'Missing required labels: {", ".join(missing_labels)}.')

        if errors:
            return False, errors
        return True, None
