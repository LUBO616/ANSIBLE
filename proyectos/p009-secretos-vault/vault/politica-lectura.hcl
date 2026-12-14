# Permite consultar una aplicación concreta del montaje KVv2.
path "kv-lab/data/aplicaciones/demo" {
  capabilities = ["read"]
}

# Requerido para comprobar que el token no tiene la política root.
path "auth/token/lookup-self" {
  capabilities = ["read"]
}
