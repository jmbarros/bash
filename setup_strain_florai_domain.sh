#!/bin/bash
####created by jmbarros at tech4it dot com dot br                      #####
####free to distributing, just give me some credits, okay ? :)         #####
#### This script comes with ABSOLUTELY NO WARRANTY !!!                 #####
###########################################################################
# Cria Route no OKD para expor strain.florai.io com TLS edge
###########################################################################

DOMAIN="strain.florai.io"
NAMESPACE="${1:-strain}"
SERVICE="${2:-strain}"
SERVICE_PORT="${3:-8080}"

check_oc() {
    if ! command -v oc &>/dev/null; then
        echo "Erro: 'oc' nao encontrado. Instale o cliente OpenShift/OKD."
        exit 1
    fi
}

check_login() {
    if ! oc whoami &>/dev/null; then
        echo "Erro: nao autenticado no OKD. Execute: oc login <url>"
        exit 1
    fi
    echo "Logado como: $(oc whoami)"
}

ensure_namespace() {
    echo "[1/3] Verificando namespace '$NAMESPACE'..."
    if ! oc get namespace "$NAMESPACE" &>/dev/null; then
        echo "Criando namespace '$NAMESPACE'..."
        oc new-project "$NAMESPACE"
    else
        oc project "$NAMESPACE"
    fi
}

create_route() {
    echo "[2/3] Criando Route para $DOMAIN..."

    # Remove route anterior se existir
    oc delete route "$SERVICE" -n "$NAMESPACE" --ignore-not-found=true

    oc apply -n "$NAMESPACE" -f - <<EOF
apiVersion: route.openshift.io/v1
kind: Route
metadata:
  name: $SERVICE
  namespace: $NAMESPACE
  labels:
    app: $SERVICE
spec:
  host: $DOMAIN
  to:
    kind: Service
    name: $SERVICE
    weight: 100
  port:
    targetPort: $SERVICE_PORT
  tls:
    termination: edge
    insecureEdgeTerminationPolicy: Redirect
  wildcardPolicy: None
EOF
}

verify() {
    echo "[3/3] Verificando Route..."
    oc get route "$SERVICE" -n "$NAMESPACE"
    echo ""
    HOST=$(oc get route "$SERVICE" -n "$NAMESPACE" -o jsonpath='{.spec.host}' 2>/dev/null)
    echo "URL: https://$HOST"
    HTTP_CODE=$(curl -sk -o /dev/null -w "%{http_code}" "https://$HOST" 2>/dev/null || echo "000")
    echo "HTTP Status: $HTTP_CODE"
    if [ "$HTTP_CODE" == "200" ] || [ "$HTTP_CODE" == "301" ] || [ "$HTTP_CODE" == "302" ]; then
        echo "Dominio $DOMAIN esta no ar!"
    else
        echo "Aviso: HTTP $HTTP_CODE. Verifique se o DNS aponta para o router do OKD e se o Service '$SERVICE' existe."
    fi
}

usage() {
    echo "Uso: $0 [namespace] [service] [port]"
    echo "  namespace: projeto OKD (default: strain)"
    echo "  service:   nome do Service (default: strain)"
    echo "  port:      porta do Service (default: 8080)"
    echo ""
    echo "Exemplo: $0 strain strain-app 8080"
}

main() {
    if [ "${1}" == "-h" ] || [ "${1}" == "--help" ]; then
        usage; exit 0
    fi
    check_oc
    check_login
    ensure_namespace
    create_route
    verify
}

main "$@"
