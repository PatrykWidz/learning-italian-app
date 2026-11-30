# learning-italian-app

A Flask app for practising Italian vocabulary (flash cards, vocabulary tests, dictionary), backed by MySQL.

## Deploying to a local (vanilla) Kubernetes cluster

The manifests in `kubernetes/` target a plain upstream cluster (kubeadm, kind, k3s, Docker Desktop, minikube…)
and do **not** rely on any cloud add-ons:

| Concern | How it is handled |
|---|---|
| Storage | Static `hostPath` PersistentVolume at `/var/lib/learning-italian/mysql` on the node (no StorageClass needed) |
| Exposing the app | `NodePort` Service on port **30080** (no LoadBalancer/Ingress controller needed) |
| Database | `mysql:8.4` Deployment + ClusterIP Service `mysql`; DB and app user created from the `mysql-credentials` Secret |
| Image | Built locally and loaded into the cluster (no registry needed) |

Everything is deployed into the `learning-italian` namespace.

### 1. Build the image

```bash
docker build -t learning-italian:latest .
```

### 2. Make the image available to the cluster

The Deployment uses `imagePullPolicy: IfNotPresent`, so the image just has to exist in the node's container runtime.
Pick the line that matches your cluster:

```bash
# kubeadm / containerd node (run on the node)
docker save learning-italian:latest | sudo ctr -n k8s.io images import -

# kind
kind load docker-image learning-italian:latest

# minikube
minikube image load learning-italian:latest

# k3s
docker save learning-italian:latest | sudo k3s ctr images import -

# Docker Desktop Kubernetes: nothing to do, it shares Docker's image store
```

### 3. Deploy

```bash
kubectl apply -k kubernetes/
kubectl -n learning-italian rollout status deployment/mysql
kubectl -n learning-italian rollout status deployment/learning-italian-deployment
```

> **Single-node control plane (kubeadm):** remove the control-plane taint so pods can be scheduled:
> `kubectl taint nodes --all node-role.kubernetes.io/control-plane-`

### 4. Open the app and load the dictionary

The app is at **http://localhost:30080** (or `http://<node-ip>:30080`).
On kind, NodePorts aren't published to the host unless you map them; use port-forwarding instead:
`kubectl -n learning-italian port-forward svc/learning-italian-service 8080:8080` → http://localhost:8080

The database starts empty. Import the words from `dictionary.csv` (safe to re-run: words already in the database are skipped):

```bash
curl http://localhost:30080/import-words
```

### Development loop with Skaffold

```bash
skaffold dev
```

It rebuilds the image, loads it into a local cluster and redeploys on changes (it uses the same `kubernetes/` kustomization).

### Cleaning up

```bash
kubectl delete -k kubernetes/
```

The MySQL data on the node (`/var/lib/learning-italian/mysql`) is kept (`Retain` policy); delete that directory to start fresh.

### Configuration

The app reads its database settings from environment variables (with a local `.env` file also supported):
`MYSQL_HOST`, `MYSQL_PORT`, `MYSQL_USER`, `MYSQL_PASSWORD`, `MYSQL_DATABASE`, `DB_CONNECT_RETRIES`.
Credentials for the cluster live in `kubernetes/mysql-secret.yaml`; change them there before deploying anywhere that isn't your own machine.
