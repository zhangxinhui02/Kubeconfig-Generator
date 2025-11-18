#!/bin/python3
import os
import yaml
import time
import base64
import argparse

# ==========以下参数可以自行编辑==========
# 禁用命令行读取参数,直接编辑脚本，使用下面的参数
DISABLE_CLI_ARGS = False
# KUBECONFIG文件相关信息
CLUSTER_NAME = ''
CLUSTER_SERVER = ''
# 定义命名空间和Service Account相关信息
NAMESPACE = 'default'
SA_NAME = ''
# 权限范围：namespace 或 cluster
SCOPE = 'namespace'
ROLE_NAME = f'{SA_NAME}-role'
ROLE_BINDING_NAME = f'{SA_NAME}-rolebinding'
SECRET_NAME = f'{SA_NAME}-secret'
# 设置权限
API_GROUPS = ["", "apps", "batch", "networking.k8s.io"]
RESOURCES = ["pods", "deployments", "daemonsets", "statefulsets", "jobs", "configmaps", "services", "ingresses"]
VERBS = ["create", "list", "get", "update", "patch", "delete"]
# 相关文件存储路径
TARGET_DIR = 'generated-files'
# ========================================


def run():
    # 根据SCOPE决定使用Role还是ClusterRole
    if SCOPE == 'cluster':
        role_yaml = f"""
kind: ClusterRole
apiVersion: rbac.authorization.k8s.io/v1
metadata:
  name: {ROLE_NAME}
rules:
- apiGroups: {str(API_GROUPS).replace("'", '"')}
  resources: {str(RESOURCES).replace("'", '"')}
  verbs: {str(VERBS).replace("'", '"')}"""

        role_binding_yaml = f"""
kind: ClusterRoleBinding
apiVersion: rbac.authorization.k8s.io/v1
metadata:
  name: {ROLE_BINDING_NAME}
subjects:
- kind: ServiceAccount
  name: {SA_NAME}
  namespace: {NAMESPACE}
roleRef:
  kind: ClusterRole
  name: {ROLE_NAME}
  apiGroup: rbac.authorization.k8s.io"""
    else:  # namespace scope
        role_yaml = f"""
kind: Role
apiVersion: rbac.authorization.k8s.io/v1
metadata:
  namespace: {NAMESPACE}
  name: {ROLE_NAME}
rules:
- apiGroups: {str(API_GROUPS).replace("'", '"')}
  resources: {str(RESOURCES).replace("'", '"')}
  verbs: {str(VERBS).replace("'", '"')}"""

        role_binding_yaml = f"""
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
  apiGroup: rbac.authorization.k8s.io"""

    YAML = f"""
apiVersion: v1
kind: ServiceAccount
metadata:
  name: {SA_NAME}
  namespace: {NAMESPACE}

---
{role_yaml}

---
{role_binding_yaml}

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

    time.sleep(1)
    secret = os.popen(f'kubectl get secret {SECRET_NAME} -n {NAMESPACE} -o yaml', 'r')
    secret = yaml.safe_load(secret)
    ca_b64 = secret['data']['ca.crt']
    token = base64.decodebytes(secret['data']['token'].encode()).decode()

    # 根据SCOPE决定是否在context中包含namespace
    if SCOPE == 'cluster':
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
    user: {SA_NAME}
  name: {SA_NAME}@{CLUSTER_NAME}
current-context: {SA_NAME}@{CLUSTER_NAME}
"""
    else:  # namespace scope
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


def main():
    parser = argparse.ArgumentParser(description='A program to generate kubeconfig file. '
                                                 'You can also edit this program to set arguments directly. '
                                                 'A kubectl command on os is required.')

    parser.add_argument('-c', '--cluster-name', required=True, action='store',
                        help='Cluster name in kubeconfig.')
    parser.add_argument('-s', '--cluster-server', required=True, action='store',
                        help='Cluster server in kubeconfig.')
    parser.add_argument('-n', '--namespace', default='default', action='store',
                        help='Namespace.')
    parser.add_argument('-N', '--sa-name', required=True, action='store',
                        help='Name of service account.')
    parser.add_argument('--scope', choices=['namespace', 'cluster'], default='namespace', action='store',
                        help='Scope of permissions: namespace or cluster. Default: namespace.')
    parser.add_argument('--role-name', action='store',
                        help='Name of role. Default: `<service_account_name>-role`.')
    parser.add_argument('--role-binding-name', action='store',
                        help='Name of role binding. Default: `<service_account_name>-rolebinding`.')
    parser.add_argument('--secret-name', action='store',
                        help='Name of secret. Default: `<service_account_name>-secret`.')
    parser.add_argument('-a', '--api-groups', action='store',
                        help='Available api groups of role. '
                             'Default: `,apps,batch`(`,` means core api group "" included).')
    parser.add_argument('-r', '--resources', action='store',
                        help='Available resources of role. '
                             'Default: `pods,deployments,daemonsets,statefulsets,jobs,configmaps,services,ingresses`.')
    parser.add_argument('-v', '--verbs', action='store',
                        help='Available verbs of role. '
                             'Default: `create,list,get,update,patch`.')
    parser.add_argument('-o', '--target-dir', action='store',
                        help='Target directory to output. Default: `./generated-files`.')
    args = parser.parse_args()

    global CLUSTER_NAME, CLUSTER_SERVER, NAMESPACE, SA_NAME, SCOPE, ROLE_NAME, ROLE_BINDING_NAME, \
        SECRET_NAME, API_GROUPS, RESOURCES, VERBS, TARGET_DIR
    if args.cluster_name:
        CLUSTER_NAME = args.cluster_name
    if args.cluster_server:
        CLUSTER_SERVER = args.cluster_server
    if args.namespace:
        NAMESPACE = args.namespace
    if args.sa_name:
        SA_NAME = args.sa_name
    if args.scope:
        SCOPE = args.scope
    if args.role_name:
        ROLE_NAME = args.role_name
    else:
        ROLE_NAME = f'{SA_NAME}-role'
    if args.role_binding_name:
        ROLE_BINDING_NAME = args.role_binding_name
    else:
        ROLE_BINDING_NAME = f'{SA_NAME}-rolebinding'
    if args.secret_name:
        SECRET_NAME = args.secret_name
    else:
        SECRET_NAME = f'{SA_NAME}-secret'
    if args.api_groups:
        API_GROUPS = args.api_groups.split(',')
    if args.resources:
        RESOURCES = args.resources.split(',')
    if args.verbs:
        VERBS = args.verbs.split(',')
    if args.target_dir:
        TARGET_DIR = args.target_dir
    run()


if __name__ == '__main__':
    if DISABLE_CLI_ARGS:
        arguments = [CLUSTER_NAME, CLUSTER_SERVER, NAMESPACE, SA_NAME,
                     ROLE_NAME, ROLE_BINDING_NAME, SECRET_NAME, TARGET_DIR]
        for argument in arguments:
            if argument == '':
                raise ValueError(f'The following arguments are required: \n'
                                 f'\t[CLUSTER_NAME, CLUSTER_SERVER, NAMESPACE, SA_NAME, ROLE_NAME, ROLE_BINDING_NAME, '
                                 f'SECRET_NAME, TARGET_DIR]')
        run()
    else:
        main()
