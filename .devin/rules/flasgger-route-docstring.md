---
description: 编写或修改Flask路由（route）时始终遵循，确保flasgger文档注释与实际参数/响应保持一致
globs: **/*.py
alwaysApply: false
trigger: always_on
---
# Flask 路由 flasgger 注释规范

## 背景
本项目使用 flasgger 根据路由函数的 docstring 自动生成 Swagger/OpenAPI 文档。docstring 必须遵循 flasgger 支持的 YAML 格式，且必须与路由实际的入参、出参保持一致，否则文档会产生误导。

## 核心要求

1. **每个新增路由必须编写完整的 flasgger 风格 docstring**，至少包含：
   - 一段中文功能说明（简要描述这个接口做什么，以及关键的业务规则，比如"若xx则跳过"这类边界行为）
   - `tags`：所属模块（如"资产模块"）
   - `security`：如需要鉴权（如 `@jwt_required()`），标注 `Bearer: []`
   - `parameters`：列出所有入参（path/query/body），每个参数写明 `name`、`in`、`type`、`required`、`description`
   - `responses`：至少列出成功响应（如 200）的完整 `schema`（字段名、类型、含义），以及常见错误响应（400/404/500等）的简要说明

2. **每次修改路由时，只要入参或响应结构发生变化，必须同步修改 docstring**，包括但不限于：
   - 新增/删除/重命名了请求参数（path/query/body 中的字段）
   - 请求参数的类型、是否必填发生变化
   - 响应 `data` 结构中新增/删除/修改了字段
   - 新增了新的错误状态码或改变了错误状态码的触发条件
   - 不允许出现"代码逻辑已经改了、但注释还是旧版本"的情况——docstring 与代码行为不一致视为本次改动未完成。

3. **格式细节**
   - `parameters` 中的每一项都要有清晰的 `description`，尤其是有特殊格式要求的参数（比如"下标列表，来自xx接口的返回顺序"这种上下文信息要写清楚，不能只写字段名）。
   - `responses` 的 `schema` 要写到具体字段层级，不能只写 `type: object` 而不展开字段。
   - 涉及业务规则的隐含行为（如"若当前集存在同名同类型资产则跳过"）要在功能说明或对应字段的 `description` 里体现出来，不要只靠代码注释。

## 参考示例风格

```python
@xxx_bp.route('/api/xxx/<int:id>', methods=['POST'])
@jwt_required()
def some_view(id):
    """
    简要功能说明（一句话）
    补充说明关键业务规则（如有）
    ---
    tags:
      - 所属模块
    security:
      - Bearer: []
    parameters:
      - name: id
        in: path
        type: integer
        required: true
        description: 说明这个参数是什么
      - in: body
        name: body
        description: 参数整体说明
        required: true
        schema:
          type: object
          required:
            - some_field
          properties:
            some_field:
              type: array
              items:
                type: integer
              description: 说明这个字段的含义和来源
    responses:
      200:
        description: 成功
        schema:
          type: object
          properties:
            code:
              type: integer
              example: 0
            msg:
              type: string
              example: 成功
            data:
              type: object
              properties:
                some_result_field:
                  type: integer
                  description: 说明这个字段
      400:
        description: 参数错误的具体情况
      404:
        description: 资源不存在的具体情况
      500:
        description: 服务器错误
    """
    ...
```

## 执行方式
- 新建路由时，docstring 与路由实现应该在同一次改动中一起完成，不要先写代码、"回头再补文档"。
- 修改路由时，先检查现有 docstring 里 `parameters` 和 `responses` 的描述是否仍然准确；如果本次改动涉及入参/响应变化，必须同步更新对应部分，并在回复中提醒我这次改动同步更新了哪些文档字段。
