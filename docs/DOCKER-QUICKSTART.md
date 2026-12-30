# Docker quick start

You need Docker with the compose plugin. Everything runs on your own machine.

1. Get the code: `git clone https://git.summitflux.com/summitflux-engineering/bastionary.git` and `cd bastionary`.
2. Create a `.env` file beside `docker-compose.yml` with your own three secrets:

   ```
   BASTION_JWT_SECRET=<32 or more random characters, e.g. the output of: openssl rand -hex 32>
   BASTION_SUPERADMIN_PASSWORD=<the administrator password you choose: 12 or more characters, used nowhere else>
   BASTION_POSTGRES_PASSWORD=<a random password for the bundled database>
   BASTION_ENCRYPTION_KEY=<a Fernet key: python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())">
   ```

   Compose refuses to start without them. Optional: `BASTION_PORT` (default 8400). The database is not published outside the compose network.
3. Start it: `docker compose up --build -d`. This builds the API image and starts it with PostgreSQL 16.
4. Check it: `curl http://localhost:8400/health` answers `{"status":"ok"}`.
5. Sign in at `http://localhost:8400/login` as `admin@bastionary.dev` with the password from step 2. The first start
   creates that administrator and the default roles and permissions; later starts leave them alone.
6. Stop it: `docker compose down`. Add `-v` to also delete the database volume.

Next: [QUICKSTART.md](QUICKSTART.md) for a first API call, [DEPLOYMENT.md](DEPLOYMENT.md) for a server install.
