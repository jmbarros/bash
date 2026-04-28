#!/bin/bash
####created by jmbarros at tech4it dot com dot br                      #####
####free to distributing, just give me some credits, okay ? :)         #####
#### This script comes with ABSOLUTELY NO WARRANTY !!!                 #####
###########################################################################
# Setup nginx virtual host + SSL (Let's Encrypt) for strain.florai.io
###########################################################################

DOMAIN="strain.florai.io"
EMAIL="admin@florai.io"
WEBROOT="/var/www/$DOMAIN"
NGINX_CONF="/etc/nginx/sites-available/$DOMAIN"
NGINX_ENABLED="/etc/nginx/sites-enabled/$DOMAIN"

check_root() {
    if [ "$(id -u)" -ne 0 ]; then
        echo "Este script precisa ser executado como root."
        exit 1
    fi
}

install_dependencies() {
    echo "[1/5] Instalando dependencias..."
    apt-get update -q
    apt-get install -y nginx certbot python3-certbot-nginx
}

create_webroot() {
    echo "[2/5] Criando diretorio web..."
    mkdir -p "$WEBROOT"
    cat > "$WEBROOT/index.html" <<EOF
<!DOCTYPE html>
<html lang="pt-BR">
<head><meta charset="UTF-8"><title>$DOMAIN</title></head>
<body><h1>$DOMAIN online!</h1></body>
</html>
EOF
    chown -R www-data:www-data "$WEBROOT"
}

configure_nginx() {
    echo "[3/5] Configurando nginx para $DOMAIN..."
    cat > "$NGINX_CONF" <<EOF
server {
    listen 80;
    server_name $DOMAIN;

    root $WEBROOT;
    index index.html index.htm;

    access_log /var/log/nginx/${DOMAIN}_access.log;
    error_log  /var/log/nginx/${DOMAIN}_error.log;

    location / {
        try_files \$uri \$uri/ =404;
    }
}
EOF
    ln -sf "$NGINX_CONF" "$NGINX_ENABLED"
    nginx -t && systemctl reload nginx
}

issue_ssl() {
    echo "[4/5] Emitindo certificado SSL para $DOMAIN..."
    certbot --nginx -d "$DOMAIN" --non-interactive --agree-tos -m "$EMAIL" --redirect
}

verify() {
    echo "[5/5] Verificando dominio..."
    HTTP_CODE=$(curl -s -o /dev/null -w "%{http_code}" "https://$DOMAIN" 2>/dev/null || echo "000")
    if [ "$HTTP_CODE" == "200" ]; then
        echo "Dominio $DOMAIN esta no ar! (HTTP $HTTP_CODE)"
    else
        echo "Aviso: dominio retornou HTTP $HTTP_CODE. Verifique o DNS e o nginx."
    fi
}

main() {
    check_root
    install_dependencies
    create_webroot
    configure_nginx
    issue_ssl
    verify
    echo ""
    echo "Setup concluido: https://$DOMAIN"
}

main
