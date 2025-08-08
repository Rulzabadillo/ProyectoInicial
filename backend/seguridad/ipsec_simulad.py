def verificar_token(request):
    token = request.headers.get('Authorization')
    return token == "EdwinAbadillo"
