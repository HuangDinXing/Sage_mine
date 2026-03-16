% Generic Thesis Template

\NeedsTeXFormat{LaTeX2e}
\ProvidesClass{thesis}[2025/01/01 Generic thesis template]

%% ─── Class Options ───────────────────────────────────────────────────────────

\newif\if@phd
\newif\if@english

\DeclareOption{phd}{\@phdtrue}
\DeclareOption{master}{\@phdfalse}
\DeclareOption{english}{\@englishtrue}
\DeclareOption{chinese}{\@englishfalse}

\DeclareRobustCommand{\@setspacing}{\doublespacing}
\DeclareOption{singlespacing}{\gdef\@setspacing{\singlespacing}}
\DeclareOption{onehalfspacing}{\gdef\@setspacing{\onehalfspacing}}

\DeclareOption*{\PassOptionsToClass{\CurrentOption}{book}}
\ExecuteOptions{master,chinese}
\ProcessOptions\relax
\LoadClass[a4paper,12pt,openany]{book}

%% ─── Required Packages ───────────────────────────────────────────────────────

\RequirePackage[top=2cm,left=3cm,bottom=3cm,right=3cm]{geometry}
\RequirePackage{xeCJK}
\RequirePackage{zhnumber}

%% \ziju: inter-CJK character spacing (modern xeCJK provides this; fallback for older versions)
\providecommand{\ziju}[1]{\def\CJKglue{\hskip #1em plus 0.1em minus 0.05em}}
\RequirePackage{setspace}
\RequirePackage{pdfpages}
\RequirePackage{chngcntr}
\RequirePackage{thesis-preamble}

%% ─── Language Labels ─────────────────────────────────────────────────────────

\if@phd
  \newcommand{\thesis@typeen}{Doctoral}
  \newcommand{\thesis@classen}{Dissertation}
  \newcommand{\thesis@typezh}{博士}
\else
  \newcommand{\thesis@typeen}{Master}
  \newcommand{\thesis@classen}{Thesis}
  \newcommand{\thesis@typezh}{碩士}
\fi
\newcommand{\thesis@classzh}{論文}

\if@english
  \newcommand{\thesis@abstractname}{Abstract}
  \newcommand{\thesis@acknowledgename}{Acknowledgements}
  \newcommand{\thesis@keywordsname}{Keywords}
  \newcommand{\thesis@advisorlabel}{Advisor:}
  \renewcommand{\contentsname}{Contents}
  \renewcommand{\listfigurename}{List of Figures}
  \renewcommand{\listtablename}{List of Tables}
  \renewcommand{\figurename}{Figure}
  \renewcommand{\tablename}{Table}
  \renewcommand{\bibname}{References}
  \renewcommand{\appendixname}{Appendix}
\else
  \newcommand{\thesis@abstractname}{摘要}
  \newcommand{\thesis@acknowledgename}{誌謝}
  \newcommand{\thesis@keywordsname}{關鍵字}
  \newcommand{\thesis@advisorlabel}{指導教授：}
  %% Use begindocument/end hook which fires after ALL \AtBeginDocument hooks,
  %% so babel/polyglossia loaded by Pandoc's template cannot override these back.
  \AddToHook{begindocument/end}{%
    \renewcommand{\contentsname}{目錄}%
    \renewcommand{\listfigurename}{圖目錄}%
    \renewcommand{\listtablename}{表目錄}%
    \renewcommand{\figurename}{圖}%
    \renewcommand{\tablename}{表}%
    \renewcommand{\bibname}{參考文獻}%
    \renewcommand{\appendixname}{附錄}%
  }%
\fi

%% ─── Chinese Section Numbering ───────────────────────────────────────────────
%%
%% Chinese:  chapter = 一、二、  section = 1.1  subsection = 1.1.1
%% English:  book class defaults (Chapter 1 → 1.1 → 1.1.1)

%% titletoc is used by both language modes for TOC chapter formatting.
\RequirePackage{titletoc}

\if@english
  %% Numbered chapter heading: "Chapter 1  Title" on a single line
  \renewcommand{\@makechapterhead}[1]{%
    \vspace*{50\p@}%
    {\parindent\z@\Centering\normalfont
      \interlinepenalty\@M
      \Huge\bfseries
      \ifnum\c@secnumdepth>\m@ne
        \if@mainmatter \@chapapp\space\thechapter\hspace{0.5em}\fi
      \fi
      #1\par\nobreak
      \vskip 40\p@
    }%
  }

  %% Starred chapter heading (used by \tableofcontents, \listoffigures, \listoftables)
  \renewcommand{\@makeschapterhead}[1]{%
    \vspace*{50\p@}%
    {\parindent\z@\Centering\normalfont
      \interlinepenalty\@M
      \Huge\bfseries
      #1\par\nobreak
      \vskip 40\p@
    }%
  }

  %% TOC chapter entry: "Chapter 1  Title"
  \titlecontents{chapter}
    [0em]{\vspace{4pt}\bfseries}
    {\chaptername~\thecontentslabel\hspace{1em}}
    {}
    {\titlerule*[0.5pc]{.}\contentspage}
\else
  %% \thechapter renders as Chinese numeral with 、(e.g. 一、) for TOC and headings.
  \renewcommand{\thechapter}{\zhnumber{\arabic{chapter}}、}

  %% Chapter heading: 一、Title (same line)
  \renewcommand{\@makechapterhead}[1]{%
    \vspace*{50\p@}%
    {\parindent\z@\Centering\normalfont
      \interlinepenalty\@M
      \Huge\bfseries
      \ifnum\c@secnumdepth>\m@ne
        \if@mainmatter \thechapter\hspace{0.5em}\fi
      \fi
      #1\par\nobreak
      \vskip 40\p@
    }%
  }

  %% Starred chapter heading (used by \tableofcontents, \listoffigures, \listoftables)
  \renewcommand{\@makeschapterhead}[1]{%
    \vspace*{50\p@}%
    {\parindent\z@\Centering\normalfont
      \interlinepenalty\@M
      \Huge\bfseries
      #1\par\nobreak
      \vskip 40\p@
    }%
  }

  %% Override section counters with pure arabic so they don't inherit the
  %% Chinese \thechapter format (which would produce "一、.1" etc.).
  \renewcommand{\thesection}{\arabic{chapter}.\arabic{section}}
  \renewcommand{\thesubsection}{\arabic{chapter}.\arabic{section}.\arabic{subsection}}
  \renewcommand{\thesubsubsection}{\arabic{chapter}.\arabic{section}.\arabic{subsection}.\arabic{subsubsection}}

  %% Tighten section heading gap: default \quad (~1em) is visually wider than
  %% the chapter style (which uses 、 as natural separator).
  \renewcommand{\@seccntformat}[1]{\csname the#1\endcsname\hspace{0.5em}}

  %% Adjust TOC numwidths to fit arabic section numbers (e.g. 1.1, 1.1.1)
  %% Book class defaults are sized for English "Chapter X" style.
  \renewcommand*{\l@section}{\@dottedtocline{1}{1.5em}{2.0em}}
  \renewcommand*{\l@subsection}{\@dottedtocline{2}{3.5em}{2.8em}}
  \renewcommand*{\l@subsubsection}{\@dottedtocline{3}{6.3em}{3.6em}}

  %% TOC chapter entry: add spacing between chapter number and title.
  \titlecontents{chapter}
    [0em]{\vspace{4pt}\bfseries}
    {\thecontentslabel\hspace{1em}}
    {}
    {\titlerule*[0.5pc]{.}\contentspage}
\fi

%% ─── Metadata Commands ───────────────────────────────────────────────────────
%%
%% Each cover field takes a single value; users fill in whatever text they need.

\DeclareRobustCommand{\university}[1]{\gdef\@university{#1}}
\DeclareRobustCommand{\college}[1]{\gdef\@college{#1}}
\DeclareRobustCommand{\department}[1]{\gdef\@department{#1}}
%% \thesistitle / \thesisauthor are used instead of \title / \author to avoid
%% conflicting with Pandoc's template which calls \title{1arg} and \author{1arg}.
\DeclareRobustCommand{\thesistitle}[1]{\gdef\@thesistitle{#1}}
\DeclareRobustCommand{\thesisauthor}[1]{\gdef\@thesisauthor{#1}}
\DeclareRobustCommand{\advisor}[1]{\gdef\@advisor{#1}}
\DeclareRobustCommand{\studentid}[1]{\gdef\@studentid{#1}}
\DeclareRobustCommand{\defenseyear}[1]{\gdef\@year{#1}}
\DeclareRobustCommand{\defensemonth}[1]{\gdef\@month{#1}}
\DeclareRobustCommand{\defenseday}[1]{\gdef\@day{#1}}
\DeclareRobustCommand{\doi}[1]{\gdef\@doi{#1}}
\DeclareRobustCommand{\keywords}[1]{\gdef\@keywords{#1}}

%% Safe defaults so missing fields don't cause errors
\university{}
\college{}
\department{}
\thesistitle{}
\thesisauthor{}
\advisor{}
\studentid{}
\defenseyear{}
\defensemonth{}
\defenseday{}

%% ─── Cover Page ──────────────────────────────────────────────────────────────
%%
%% \@coverline{label}{value}
%% Stretches the label to \@coverlabelwidth so colons align across rows.
%% e.g. \@coverline{研究生}{張三}  →  研 究 生：張三
%%      \@coverline{指導教授}{林四}  →  指導教授：林四

\newlength{\@coverlabelwidth}
\setlength{\@coverlabelwidth}{4em}
\newcommand{\@coverline}[2]{%
  \makebox[\@coverlabelwidth][s]{#1}：#2\par%
}

\DeclareRobustCommand{\makecover}{%
  \begin{titlepage}
    \begin{singlespace}
    \begin{center}
      \if@english
        %% English-primary cover
        {\fontsize{26}{39}\bfseries\selectfont
          \ifx\@university\empty\else{\ziju{0.5}\@university}\par\fi}
        \vspace{1em}
        {\fontsize{22}{33}\selectfont
          \ifx\@college\empty\else\@college\par\fi
          \ifx\@department\empty\else\@department\par\fi
          \thesis@typeen~\thesis@classen\par}
        \vfill
        {\fontsize{22}{33}\selectfont
          \ifx\@thesistitle\empty\else\@thesistitle\par\fi}
        \vfill
        {\fontsize{18}{27}\selectfont
          \begin{tabular}{@{}l@{: }l@{}}
            \makebox[4em][s]{Student} & \@thesisauthor \\[0.5em]
            \makebox[4em][s]{Advisor} & \@advisor,~Ph.D. \\
          \end{tabular}}
        \vfill
        {\fontsize{18}{27}\selectfont
          \ifx\@year\empty\else
            \ifx\@month\empty\else\@month,~\fi\@year
          \fi}
      \else
        %% Chinese-primary cover
        {\fontsize{26}{39}\bfseries\selectfont
          \ifx\@university\empty\else{\ziju{0.5}\@university}\par\fi}
        \vspace{1em}
        {\fontsize{22}{33}\selectfont
          \ifx\@college\empty\else\@college\par\fi
          \ifx\@department\empty\else\@department\par\fi
          \thesis@typezh\thesis@classzh\par}
        \vfill
        {\fontsize{22}{33}\selectfont
          \@thesistitle\par}
        \vfill
        {\fontsize{18}{27}\selectfont
          \begin{tabular}{@{}l@{：}l@{}}
            \makebox[4em][s]{研究生} & \@thesisauthor \\[0.5em]
            \makebox[4em][s]{指導教授} & \@advisor~博士 \\
          \end{tabular}}
        \vfill
        {\fontsize{18}{27}\selectfont
          \ifx\@year\empty\else
            中華民國~\@year~年%
            \ifx\@month\empty\else~\@month~月\fi
          \fi}
      \fi
    \end{center}
    \end{singlespace}
  \end{titlepage}
  \setcounter{page}{1}%
}

%% ─── Front Matter Environments ───────────────────────────────────────────────

\newcommand{\thesiskeywords}[1]{%
  \vspace{1em}%
  \noindent\textbf{\thesis@keywordsname:} #1%
}

\newenvironment{abstractpage}
  {\if@openright\cleardoublepage\else\clearpage\fi
   \chapter*{\centerline{\thesis@abstractname}}
   \addcontentsline{toc}{chapter}{\thesis@abstractname}
   \quotation}
  {\endquotation}

\newenvironment{acknowledgepage}
  {\if@openright\cleardoublepage\else\clearpage\fi
   \chapter*{\centerline{\thesis@acknowledgename}}
   \addcontentsline{toc}{chapter}{\thesis@acknowledgename}
   \quotation}
  {\endquotation}

%% ─── Front Matter Layout ─────────────────────────────────────────────────────
%%
%% Layout order is fixed here. Python processors only inject data via setters;
%% they do not emit \AtBeginDocument or control rendering order directly.

\newif\if@cover
\newif\if@abstract
\newif\if@acknowledge
\newif\if@toc
\newif\if@lof
\newif\if@lot

\newcommand{\enablethesiscover}{\@covertrue}
\newcommand{\enablethesistoc}{\@toctrue}
\newcommand{\enablelistoffigures}{\@loftrue}
\newcommand{\enablelistoftables}{\@lottrue}

\long\def\thesis@abstract{}
\long\def\setthesisabstract#1{\@abstracttrue\long\gdef\thesis@abstract{#1}}

\long\def\thesis@acknowledgement{}
\long\def\setthesisacknowledgement#1{\@acknowledgetrue\long\gdef\thesis@acknowledgement{#1}}

%% Figure/table counts from previous compile pass (written to aux at end of each run).
%% On first compile these are 0; subsequent runs read the correct counts.
\providecommand{\thesis@figurecount}{0}
\providecommand{\thesis@tablecount}{0}
\AtEndDocument{%
  \immediate\write\@auxout{%
    \string\gdef\string\thesis@figurecount{\arabic{figure}}}%
  \immediate\write\@auxout{%
    \string\gdef\string\thesis@tablecount{\arabic{table}}}%
}

\newcommand{\makethesisfrontmatter}{%
  \if@abstract
    \begin{abstractpage}\thesis@abstract\end{abstractpage}
  \fi
  \if@acknowledge
    \begin{acknowledgepage}\thesis@acknowledgement\end{acknowledgepage}
  \fi
  %% \tableofcontents, \listoffigures, \listoftables use \chapter* internally,
  %% which does not add itself to the TOC. We manually add each entry so they
  %% appear in the generated table of contents.
  \if@toc
    \clearpage\phantomsection
    \addcontentsline{toc}{chapter}{\contentsname}%
    \tableofcontents
  \fi
  \if@lof\ifnum\thesis@figurecount>0\relax
    \clearpage\phantomsection
    \addcontentsline{toc}{chapter}{\listfigurename}%
    \listoffigures
  \fi\fi
  \if@lot\ifnum\thesis@tablecount>0\relax
    \clearpage\phantomsection
    \addcontentsline{toc}{chapter}{\listtablename}%
    \listoftables
  \fi\fi
}

%% Use begindocument/end so this runs AFTER the Chinese label overrides
%% (which also live in begindocument/end, declared earlier in this file).
\AddToHook{begindocument/end}{%
  \if@cover\makecover\fi
  \makethesisfrontmatter
}

%% ─── Document Settings ───────────────────────────────────────────────────────

%% Remove chapter prefix from figure/table numbers (e.g. "圖 1" not "圖 1.1")
\counterwithout{figure}{chapter}
\counterwithout{table}{chapter}

\setcounter{tocdepth}{2}
\setlength{\parindent}{2em}
\pagestyle{plain}
\@setspacing
