#!/bin/python3
import os
import base64
import yaml

# KUBECONFIG文件相关信息
CLUSTER_NAME = 'cluster.mikumikumi.xyz'
CLUSTER_SERVER = 'https://cluster.mikumikumi.xyz:6443'
# 定义命名空间和Service Account相关信息
NAMESPACE = 'default'
SA_NAME = 'test'
ROLE_NAME = f'{SA_NAME}-role'
ROLE_BINDING_NAME = f'{SA_NAME}-rolebinding'
SECRET_NAME = f'{SA_NAME}-secret'
# 设置权限
RESOURCES = ["*"]
VERBS = ["*"]
# 相关文件存储路径
TARGET_DIR = 'generated-files'


YAML = f"""
apiVersion: v1
kind: ServiceAccount
metadata:
  name: {SA_NAME}
  namespace: {NAMESPACE}

---

kind: Role
apiVersion: rbac.authorization.k8s.io/v1
metadata:
  namespace: {NAMESPACE}
  name: {ROLE_NAME}
rules:
- apiGroups: [""]
  resources: {str(RESOURCES).replace("'", '"')}
  verbs: {str(VERBS).replace("'", '"')}

---

kind: RoleBinding
apiVersion: rbac.authorization.k8s.io/v1
metadata:
  name: {ROLE_BINDING_NAME}
  namespace: {NAMESPACE}
subjects:
- kind: ServiceAccount
  name: {SA_NAME}
  namespace: {NAMESPACE}
roleRef:
  kind: Role
  name: {ROLE_NAME}
  apiGroup: rbac.authorization.k8s.io
  
---

apiVersion: v1
kind: Secret
type: kubernetes.io/service-account-token
metadata:
  name: {SECRET_NAME}
  namespace: {NAMESPACE}
  annotations:
    kubernetes.io/service-account.name: "{SA_NAME}"
"""

if not os.path.exists(TARGET_DIR):
    os.makedirs(TARGET_DIR)

yaml_path = os.path.join(TARGET_DIR, "sa-role-rolebinding-secret.yaml")
with open(yaml_path, "w") as f:
    f.write(YAML)
if os.system(f'kubectl apply -f {yaml_path}') != 0:
    exit(1)

secret = os.popen(f'kubectl get secret {SECRET_NAME} -n {NAMESPACE} -o yaml', 'r')
secret = yaml.safe_load(secret)
ca_b64 = secret['data']['ca.crt']
token = base64.decodebytes(secret['data']['token'].encode()).decode()

KUBECONFIG = f"""
apiVersion: v1
kind: Config
clusters:
- cluster:
    certificate-authority-data: {ca_b64}
    server: {CLUSTER_SERVER}
  name: {CLUSTER_NAME}
users:
- name: {SA_NAME}
  user:
    token: {token}
contexts:
- context:
    cluster: {CLUSTER_NAME}
    namespace: {NAMESPACE}
    user: {SA_NAME}
  name: {SA_NAME}@{CLUSTER_NAME}
current-context: {SA_NAME}@{CLUSTER_NAME}
"""

kubeconfig_path = os.path.join(TARGET_DIR, 'kubeconfig')
with open(kubeconfig_path, "w") as f:
    f.write(KUBECONFIG)
