def application(environ, start_response):
    """
    A simple WSGI application that returns a "Hello, World!" response.
    """
    status = '200 OK'
    headers = [('Content-Type', 'text/plain')]
    start_response(status, headers)
    
    return [b'Hello, World!']