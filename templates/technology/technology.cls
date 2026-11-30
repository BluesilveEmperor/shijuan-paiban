% ============================================================================
%  technology.cls —— 高中技术（信息技术 / 通用技术）试卷与解析版
% ----------------------------------------------------------------------------
%  版式依据：
%    2611 / 2606 浙江技术卷扫描件（技术卷 = 第一部分信息技术 + 第二部分通用技术）
%    LaTeX模板/试题卷/信息/main.tex（已有草稿）
%    纸张 A4；四周页边距 2.5cm；正文 11pt，行距 1.3
%    页脚「技术（信息）试题　第 N 页（共 M 页）」
% ----------------------------------------------------------------------------
%  用法：
%    \documentclass{technology}             % 试题卷
%    \documentclass[answers]{technology}    % 解析版（页脚改为「技术（信息）答案」）
%    题型命令（examtitle / parthead / question / code …）由 technology.sty 提供，
%    已随本类自动载入；也可 \usepackage{technology} 搭配 ctexart 使用。
% ============================================================================
\NeedsTeXFormat{LaTeX2e}
\ProvidesClass{technology}[2026/11/30 v1.0 高中技术卷/解析版排版模板]

% ------------------------------ 类选项 ------------------------------
\newif\iftech@answers \tech@answersfalse
\DeclareOption{answers}{\tech@answerstrue}
\DeclareOption*{\PassOptionsToClass{\CurrentOption}{ctexart}}
\ProcessOptions\relax

\LoadClass[UTF8,zihao=5,a4paper,oneside]{ctexart}

% ------------------------------ 页面 ------------------------------
\RequirePackage{geometry}
\geometry{a4paper, margin=2cm, footskip=0.9cm}
\linespread{1.25}\selectfont
\setlength{\emergencystretch}{2em}

% ------------------------------ 页码 ------------------------------
\RequirePackage{fancyhdr}
\RequirePackage{lastpage}
\pagestyle{fancy}
\fancyhf{}
\renewcommand{\headrulewidth}{0pt}
\renewcommand{\footrulewidth}{0pt}
\iftech@answers
  \fancyfoot[C]{技术（信息）答案第\thepage 页（共\pageref{LastPage}页）}
\else
  \fancyfoot[C]{技术（信息）试题第\thepage 页（共\pageref{LastPage}页）}
\fi

% ------------------------------ 题型命令 ------------------------------
\usepackage{circuitikz}
\RequirePackage{technology}

\endinput
