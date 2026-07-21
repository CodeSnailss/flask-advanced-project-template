-- 示例建表 SQL（与 app/models 保持一致）
-- 在 docker-compose 首次启动 MySQL 时自动执行；本地开发亦可手动导入。
SET NAMES utf8mb4;

CREATE TABLE IF NOT EXISTS `user` (
  `id`            BIGINT       NOT NULL AUTO_INCREMENT,
  `email`         VARCHAR(255) NOT NULL COMMENT '邮箱（登录账号）',
  `password_hash` VARCHAR(256) NOT NULL COMMENT '密码哈希',
  `nickname`      VARCHAR(80)  NOT NULL DEFAULT '' COMMENT '昵称',
  `uid`           VARCHAR(32)  NOT NULL COMMENT '用户唯一标识（展示用）',
  `avatar_url`    VARCHAR(512) NOT NULL DEFAULT '' COMMENT '头像URL',
  `status`        SMALLINT     NOT NULL DEFAULT 1 COMMENT '1正常 0禁用',
  `last_login_at` DATETIME     NULL COMMENT '最后登录时间',
  `created_at`    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_at`    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_email` (`email`),
  UNIQUE KEY `uk_uid` (`uid`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='C端用户';

CREATE TABLE IF NOT EXISTS `admin_user` (
  `id`            BIGINT       NOT NULL AUTO_INCREMENT,
  `username`      VARCHAR(80)  NOT NULL COMMENT '用户名',
  `password_hash` VARCHAR(256) NOT NULL COMMENT '密码哈希',
  `role`          VARCHAR(20)  NOT NULL DEFAULT 'admin' COMMENT '角色：super_admin/admin/operator',
  `status`        SMALLINT     NOT NULL DEFAULT 1 COMMENT '1正常 0禁用',
  `last_login_at` DATETIME     NULL COMMENT '最后登录时间',
  `created_at`    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_at`    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_username` (`username`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='后台管理员';

CREATE TABLE IF NOT EXISTS `token_blocklist` (
  `id`           BIGINT      NOT NULL AUTO_INCREMENT,
  `jti`          VARCHAR(36) NOT NULL COMMENT 'JWT唯一标识',
  `subject_type` VARCHAR(20) NOT NULL DEFAULT 'user' COMMENT '令牌主体类型：user/admin_user',
  `created_at`   DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_jti` (`jti`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='JWT令牌黑名单';

-- 示例管理员账号（用户名：superadmin，密码：a1b2c3d45，生产环境请务必修改）
-- 密码哈希由 werkzeug generate_password_hash 生成，可用脚本重新生成后替换。
INSERT INTO `admin_user` (`username`, `password_hash`, `role`, `status`)
VALUES (
  'superadmin',
  'scrypt:32768:8:1$oiQQ7ZQOWkm2eqC8$5c9e2115dbf4025a172288671e3d8d44473703aa9653b85b6cb9ebfd2f67ba74ffa28b86ee67750d61dfba0bbff4591f811e76ffa3bc140510772b9f7f50874c',
  'super_admin',
  1
);
