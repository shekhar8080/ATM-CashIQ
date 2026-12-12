import requests

class APIError(RuntimeError):
    pass

class Client:
    def __init__(self, base_url):
        self.base_url = base_url.rstrip('/')

    def get(self, path, **params):
        try:
            response = requests.get(self.base_url + path, params={k:v for k,v in params.items() if v is not None}, timeout=(5,30))
            response.raise_for_status()
            return response.json()
        except (requests.RequestException, ValueError) as exc:
            raise APIError(f'API request failed: {path}') from exc

    def all(self, path, **params):
        result = []
        for offset in range(0, 100000, 1000):
            page = self.get(path, limit=1000, offset=offset, **params)
            items = page['items']
            if page['returned'] != len(items) or page['offset'] != offset:
                raise APIError('Invalid pagination response')
            result.extend(items)
            if len(items) < 1000:
                return result
        raise APIError('Result exceeds dashboard pagination limit; narrow filters')
