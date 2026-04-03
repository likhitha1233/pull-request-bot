import requests
import time
from requests.exceptions import HTTPError

class GitHubAPI:
    def __init__(self, token):
        self.token = token
        self.base_url = 'https://api.github.com'

    def _request_with_retries(self, method, url, **kwargs):
        retries = 5
        backoff = 1  # initial backoff time in seconds

        for attempt in range(retries):
            response = requests.request(method, url, headers=self._get_headers(), **kwargs)
            if response.status_code == 200:
                return response.json()
            elif response.status_code in (429, 503):  # Rate limit exceeded or service unavailable
                time.sleep(backoff)
                backoff *= 2  # Exponential backoff
            else:
                response.raise_for_status()  # Raise an error for other status codes
        raise Exception('Max retries exceeded')

    def _get_headers(self):
        return {'Authorization': f'token {self.token}', 'Accept': 'application/vnd.github.v3+json'}

    def fetch_pull_requests(self, repo):
        url = f'{self.base_url}/repos/{repo}/pulls'
        return self._request_with_retries('GET', url)

    def post_comment(self, repo, pull_number, comment):
        url = f'{self.base_url}/repos/{repo}/issues/{pull_number}/comments'
        data = {'body': comment}
        return self._request_with_retries('POST', url, json=data)
