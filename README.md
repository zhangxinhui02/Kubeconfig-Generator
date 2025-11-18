# Kubeconfig-Generator

一个快速生成Kubeconfig的命令行程序/脚本。

---

在CI/CD及其他k8s自动化操作流程中，需要对客户端身份进行验证。生成认证信息较为麻烦，且不方便批量生成。

此程序可以按照权限要求，快速生成kubeconfig文件供客户端使用。

具体生成的k8s资源有：
- `serviceaccounts`: 认证使用的sa。
- `role` 或 `clusterrole`: 权限控制的角色（根据权限范围决定）。
- `rolebinding` 或 `clusterrolebinding`: 绑定sa和role/clusterrole（根据权限范围决定）。
- `secrets`: sa对应的认证token。

注意：此程序运行需要操作系统上有可用的`kubectl`命令。

## 使用方法

可以从命令行调用程序，也可以把此程序当作脚本来运行。

### 命令行调用

使用方法：
```sh
python3 kubeconfig-generator.py \
    [-h] \
    -c CLUSTER_NAME \
    -s CLUSTER_SERVER \
    [-n NAMESPACE] \
    -N SA_NAME \
    [--scope SCOPE] \
    [--role-name ROLE_NAME] \
    [--role-binding-name ROLE_BINDING_NAME] \
    [--secret-name SECRET_NAME] \
    [-a API_GROUPS] \
    [-r RESOURCES] \
    [-v VERBS] \
    [-o TARGET_DIR]
```

参数选项：
```text
  -h, --help
        显示帮助信息并退出。

  -c CLUSTER_NAME, --cluster-name CLUSTER_NAME
        必填。Kubeconfig文件中的cluster name。

  -s CLUSTER_SERVER, --cluster-server CLUSTER_SERVER
        必填。Kubeconfig文件中的cluster server地址。

  -n NAMESPACE, --namespace NAMESPACE
        命名空间。默认为`default`。

  -N SA_NAME, --sa-name SA_NAME
        必填。sa的名称。

  --scope SCOPE
        权限范围：namespace 或 cluster。默认为 namespace。
        当设置为 cluster 时，将创建 ClusterRole 和 ClusterRoleBinding，
        生成的 kubeconfig 不限制命名空间访问。
        当设置为 namespace 时，将创建 Role 和 RoleBinding，
        生成的 kubeconfig 限制在指定命名空间内访问。

  --role-name ROLE_NAME
        role的名称。默认为`<service_account_name>-role`。默认为`<service_account_name>-role`。

  --role-binding-name ROLE_BINDING_NAME
        rolebinding的名称。默认为`<service_account_name>-rolebinding`。

  --secret-name SECRET_NAME
        secret的名称。默认为`<service_account_name>-secret`。

  -a API_GROUPS, --api-groups API_GROUPS
        role的api-groups权限字段。默认为`,apps,batch`（`,`表示核心API组""已被包括）。

  -r RESOURCES, --resources RESOURCES
        role的resources权限字段。默认为`pods,deployments,daemonsets,statefulsets,jobs,configmaps,services,ingresses`。

  -v VERBS, --verbs VERBS
        role的verbs权限字段。默认为`create,list,get,update,patch`。

  -o TARGET_DIR, --target-dir TARGET_DIR
        输出文件的目录。默认为`./generated-files`。
```

### 脚本运行

若一次性需要设置的参数较多，命令行调用较麻烦，可以直接编辑本文件，填写参数后直接运行。

编辑程序开头的`DISABLE_CLI_ARGS`为`True`，之后修改下方的参数即可。

*大部分参数有初始值，需要保证所有参数不为空。*

在脚本模式下，可以通过修改 `SCOPE` 参数来指定权限范围：
- `SCOPE = 'namespace'`：生成命名空间级别的 kubeconfig（默认）
- `SCOPE = 'cluster'`：生成集群级别的 kubeconfig

编辑完成之后直接运行脚本即可。
