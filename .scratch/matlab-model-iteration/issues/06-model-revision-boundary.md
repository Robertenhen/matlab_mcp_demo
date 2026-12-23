# 模型修订的边界

Label: wayfinder:grilling  
Type: grilling  
Status: resolved

## Question

一个可复现、可回滚的模型检查点至少必须包含哪些内容？

## Answer

**模型修订**是不可变、自包含的工件集合，包含模型文件、关联 MATLAB 脚本、所需数据和输入、验证配置，以及 MATLAB 版本和工具箱清单。`.slx` 是核心文件但不是完整修订。

## Comments

- 2026-12-22：用户确认“全部按推荐”。
