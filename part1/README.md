# Part 1 commands

```bash
# 4.1
docker pull gosonic/sonic:latest
docker image history gosonic/sonic:latest
docker image inspect gosonic/sonic:latest --format '{{json .Config.ExposedPorts}}'
docker run -d --name hello-cc -p 8080:<container-port> gosonic/sonic:latest
docker logs hello-cc
docker run -d --name hello-cc2 -p 8081:<container-port> gosonic/sonic:latest
docker stop hello-cc hello-cc2 && docker rm hello-cc hello-cc2 && docker ps -a

# 4.2
docker build -t cc-hello:full . && docker run --rm cc-hello:full
docker build -f slim.Dockerfile -t cc-hello:slim .
docker images cc-hello
docker tag cc-hello:slim ghcr.io/<username>/cc-hello:slim
docker push ghcr.io/<username>/cc-hello:slim
docker rmi ghcr.io/<username>/cc-hello:slim
docker run --rm ghcr.io/<username>/cc-hello:slim

# 4.3 (cache): build, change one comment in app.py, build again -> CACHED on pip layer
# 4.4
cd secrets
docker build -f Dockerfile.leaky -t secret-leaky . && docker run --rm secret-leaky
docker save -o leaky.tar secret-leaky && mkdir leaky-layers && tar -xf leaky.tar -C leaky-layers
grep -rl "cloud-hw2" leaky-layers   # or open each layer tar separately
docker build --no-cache -f Dockerfile.secret --secret id=demo,src=secret.txt -t secret-safe .
docker save -o safe.tar secret-safe && docker image inspect secret-safe
docker image history --no-trunc secret-safe
```
