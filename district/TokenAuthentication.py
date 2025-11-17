import pytz
from rest_framework.authentication import SessionAuthentication
from django.utils.translation import ugettext_lazy as _
from django.core.cache import cache
import datetime
from rest_framework.authentication import BaseAuthentication,TokenAuthentication
from rest_framework import exceptions
from rest_framework.authtoken.models import Token
from rest_framework import HTTP_HEADER_ENCODING


# get token info from request header
def get_authorization_header(request):
    """
    Return request's 'Authorization:' header, as a bytestring.

    Hide some test client ickyness where the header can be unicode.
    """
    auth = request.META.get('HTTP_AUTHORIZATION', b'')
    if isinstance(auth, type('')):
        # Work around django test client oddness
        auth = auth.encode(HTTP_HEADER_ENCODING)
    return auth
	
class ExpiringTokenAuthentication(BaseAuthentication):
    def authenticate(self, request):
        auth = get_authorization_header(request)
        if not auth:
            return None
        try:
            token = auth.decode()
        except UnicodeError:
            msg = _('Invalid token header. Token string should not contain invalid characters.')
            raise exceptions.AuthenticationFailed(msg)
        return authenticate_credentials(token)

    def authenticate_credentials(self, key):
        # cache mechanism
        # search from cache first
        #token_cache = 'token_' + key
        #cache_user = cache.get(token_cache)
        #if cache_user:
        #    return (cache_user.user, cache_user)  
        try:
            token = self.model.objects.get(key=key[6:])

        except self.model.DoesNotExist:
            raise exceptions.AuthenticationFailed('Token DoesNotExist')

        if not token.user.is_active:
            raise exceptions.AuthenticationFailed('user is forbidden')

        utc_now = datetime.datetime.utcnow()

        if  (utc_now.replace(tzinfo=pytz.timezone("UTC")) - token.created.replace(tzinfo=pytz.timezone("UTC"))).days > 14:  # set available 14 days
            raise exceptions.AuthenticationFailed('token expired')

        #if token:
        #    token_cache = 'token_' + key
        #    cache.set(token_cache, token, 24 * 7 * 60 * 60)  # add token_xxx to cache
        return (token.user, token)