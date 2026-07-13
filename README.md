# AI-Powered-Honeypot

## Comandi

* **Avvio completo (in background):** `docker-compose up -d`
* **Visualizzazione log (in tempo reale):** `docker logs -f [nome_container]`
* **Riavvio di un container:** `docker-compose restart [nome_container]`
* **Spegnimento totale:** `docker-compose down`
* **Collegamento SSH:** `ssh root@localhost -p 2222`
* **Reset impronta SSH:** `ssh-keygen -R "[localhost]:2222"`
* **Vedere logs di un Container:** `docker logs --tail 50 [nome_container]`
* **Entrare dentro un container:** `docker exec -it [nome_container] /bin/bash`
* **Verifica container attivi:** `docker ps`
