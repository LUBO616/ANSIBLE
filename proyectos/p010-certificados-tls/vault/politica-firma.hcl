path "pki-lab/roles/servidores-lab" {
  capabilities = ["read"]
}
path "pki-lab/sign/servidores-lab" {
  capabilities = ["update"]
}
path "auth/token/revoke-self" {
  capabilities = ["update"]
}
