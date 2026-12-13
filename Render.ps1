[CmdletBinding()]
param(
    [ValidateSet(3840,1920,1280,960)][int]$Width=3840,
    [ValidateRange(1,12)][int]$Threads=5,
    [ValidateRange(8,27)][int]$Crf=16,
    [string]$Only='',
    [switch]$Setup,
    [switch]$ProbeOnly,
    [switch]$CheckOnly,
    [switch]$ScoreOnly,
    [switch]$Clean,
    [switch]$Force,
    [string]$PythonPath='',
    [string]$LibraryPath=''
)
# All writes, including Python and C build caches, stay under the local project.
$ErrorActionPreference='Stop'
$project=(Get-Item -LiteralPath $PSScriptRoot -Force).FullName
function Assert-AccordLocation {
    param([string]$Folder)
    $a=Get-Item -LiteralPath $Folder -Force
    while($null -ne $a) {
        if($a.FullName -notmatch '^[Dd]:\\' -or ($a.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
            throw "Use a regular project folder on D for Accord. Check $Folder"
        }
        $a=$a.Parent
    }
}
function New-AccordArea {
    param([string]$Name)
    $path=Join-Path $project $Name
    if (!(Test-Path -LiteralPath $path)) { [void][System.IO.Directory]::CreateDirectory($path) }
    Assert-AccordLocation $path
    return $path
}
function Invoke-AccordProgram {
    param([string]$Executable,[string[]]$Arguments)
    & $Executable @Arguments
    if($LASTEXITCODE -ne 0){throw ("Exit {0} from {1}" -f $LASTEXITCODE,$Executable)}
}
Assert-AccordLocation $project
foreach ($folder in 'src','assets','assets\audio','assets\motion','assets\stills') {Assert-AccordLocation (Join-Path $project $folder)}
$temp=New-AccordArea 'scratch'
$screen=New-AccordArea 'screening'
if ($LibraryPath){
    if ($Setup) {throw 'Setup applies only to the local lib folder.'}
    $install=(Get-Item -LiteralPath $LibraryPath -Force).FullName
    Assert-AccordLocation $install
    $compiler=Join-Path $install 'compiler'
    Assert-AccordLocation $compiler
} else {
    $install=New-AccordArea 'lib'
    $compiler=New-AccordArea 'lib\compiler'
}
foreach ($special in @('scratch\Sound','scratch\zigroot','scratch\zigwork','scratch\pip','scratch\local','scratch\app','scratch\cache')) {
    if (Test-Path -LiteralPath (Join-Path $project $special)){Assert-AccordLocation (Join-Path $project $special)}
}
$settings=@{
    TEMP=$temp; TMP=$temp; TMPDIR=$temp
    HOME=$temp; APPDATA=(Join-Path $temp 'app'); LOCALAPPDATA=(Join-Path $temp 'local')
    PIP_CACHE_DIR=(Join-Path $temp 'pip'); PIP_DISABLE_PIP_VERSION_CHECK='1'
    XDG_CACHE_HOME=(Join-Path $temp 'cache'); PYTHONPYCACHEPREFIX=(Join-Path $temp 'pycache')
    ZIG_LOCAL_CACHE_DIR=(Join-Path $temp 'zigwork'); ZIG_GLOBAL_CACHE_DIR=(Join-Path $temp 'zigroot')
    ZIG_LIB_DIR=(Join-Path $compiler 'ziglang\lib')
    PYTHONUTF8='1'; PYTHONNOUSERSITE='1'; PYTHONDONTWRITEBYTECODE='1'; PYTHONPATH=$install
    MKL_NUM_THREADS='1'; OMP_NUM_THREADS='1'; OPENBLAS_NUM_THREADS='1'
    OPENCV_OPENCL_RUNTIME='disabled'; OPENCV_LOG_LEVEL='ERROR'; FFREPORT=$null
}
$restore=@{}
$exclusive=$null
Push-Location -LiteralPath $project
try {
    foreach ($entry in $settings.GetEnumerator()) {
        $restore[$entry.Key]=[Environment]::GetEnvironmentVariable($entry.Key,'Process')
        if ($entry.Key -eq 'FFREPORT') {$env:FFREPORT=$null}
        else {[Environment]::SetEnvironmentVariable($entry.Key,$entry.Value,'Process')}
    }
    $exclusive=[IO.File]::Open((Join-Path $temp 'Build.lock'),[IO.FileMode]::OpenOrCreate,[IO.FileAccess]::ReadWrite,[IO.FileShare]::None)
    if (!$PythonPath) { $PythonPath=$env:FILM_PYTHON }
    if (!$PythonPath) {
        $node=Get-Command node.exe -CommandType Application -ErrorAction SilentlyContinue
        if ($node){
            $maybe=Join-Path ((Get-Item -LiteralPath $node.Source).Directory.Parent.Parent.FullName) 'python\python.exe'
            if (Test-Path -LiteralPath $maybe) {$PythonPath=$maybe}
        }
        if (!$PythonPath) {$PythonPath=(Get-Command python.exe -CommandType Application).Source}
    }
    $cc=Join-Path $compiler 'ziglang\zig.exe'
    [void](Get-Command ffmpeg.exe -CommandType Application)
    [void](Get-Command ffprobe.exe -CommandType Application)
    if ($Setup) {
        # Pin the tested wheels. The host already provides NumPy and Pillow on Codex.
        $pipArgs=@('-B','-m','pip','install','--only-binary=:all:','--disable-pip-version-check','--no-input','--no-deps','--no-cache-dir','--no-compile','--target')
        $packages=@()
        foreach ($pair in (@('numpy','numpy==2.3.5'),@('PIL','Pillow==13.0.0'),@('cv2','opencv-python-headless==4.12.0.88'),@('fontTools','fonttools==4.60.1'))) {
            $module=$pair[0]
            $have=(& $PythonPath -B -c "import importlib.util as u; print(int(u.find_spec('$module') is not None))")
            if($LASTEXITCODE -ne 0){throw 'Python probe failed'}
            if($have -ne '1'){$packages+=$pair[1]}
        }
        if ($packages.Count) {Invoke-AccordProgram $PythonPath ($pipArgs+@($install)+$packages)}
        if (!(Test-Path -LiteralPath $cc)) {Invoke-AccordProgram $PythonPath ($pipArgs+@($compiler,'ziglang==0.13.0'))}
    }
    if (!(Test-Path -LiteralPath $cc)) {throw 'Local Zig compiler missing. Run .\Render.ps1 -Setup -ProbeOnly first.'}
    Invoke-AccordProgram $PythonPath @('-B','-c','import sys;sys.path.insert(0,"src");from check import font_check;import cv2,numpy,PIL;print(sys.version.split()[0],numpy.__version__,PIL.__version__,cv2.__version__,font_check())')
    if($CheckOnly) {
        $ending=if($Clean){'-Clean'}else{''}
        $variants=if ($Width -eq 3840){@("WhenISayWe-Silver-4K$ending","WhenISayWe-Silver$ending")}elseif ($Width -eq 1920){@("WhenISayWe-Silver$ending")}else{@("WhenISayWe-Silver-$Width$ending")}
        foreach ($stem in $variants){
            $test=@('-B','src/check.py',(Join-Path $screen ($stem+'.mp4')))
            if($Clean){$test+='--clean'}
            Invoke-AccordProgram $PythonPath $test
        }
        if ($Width -eq 3840) {
            $test=@('-B','src/finish.py','compare')
            if($Clean){$test+='--clean'}
            Invoke-AccordProgram $PythonPath $test
        }
        return
    }
    foreach ($unit in @('Optics','Ripples')) {
        $dll=Join-Path $temp ($unit+'.dll')
        $source=Join-Path $project ('src\'+$unit.ToLowerInvariant()+'.c')
        $flag=Join-Path $temp ($unit+'.sha256')
        $stub=Join-Path $temp ($unit+'.lib')
        foreach ($file in @($source,$dll,$flag,$stub)) {
            if ((Test-Path -LiteralPath $file) -and (Get-Item -LiteralPath $file).LinkType) {throw "Linked file $file"}
        }
        $digest=(Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash
        if ($Force -or !(Test-Path -LiteralPath $dll) -or !(Test-Path -LiteralPath $flag) -or ((Get-Content -LiteralPath $flag -Raw).Trim() -ne $digest)) {
            Invoke-AccordProgram $cc @('cc','-shared','-s','-O3','-march=native','-ffast-math','-fno-math-errno','-fno-sanitize=undefined',("-Wl,--out-implib,"+$stub),$source,'-o',$dll)
            $digest | Set-Content -LiteralPath $flag -Encoding ascii
        }
    }
    if ($ProbeOnly) {
        Invoke-AccordProgram $PythonPath @('-B','-c','import sys;sys.path.insert(0,"src");from film import Film;f=Film(640,2);print([f.frame(i).shape for i in (34,168,245,955,1569,1963,2192,2340,3200,3372,4247,4395,4644)]);f.close()')
        return
    }
    if(!$Only -or $ScoreOnly) {Invoke-AccordProgram $PythonPath @('-B','src/score.py')}
    if($ScoreOnly){return}
    $argsVideo=@('-B','src/render.py','--width',"$Width",'--threads',"$Threads",'--crf',"$Crf",'--preset','fast')
    if($Only){$argsVideo+=@('--only',$Only)}
    if($Clean){$argsVideo+='--clean'}
    if($Force){$argsVideo+='--force'}
    Invoke-AccordProgram $PythonPath $argsVideo
    if(!$Only) {
        if ($Width -eq 3840) {
            $argsFinal=@('-B','src/finish.py','all','--threads',"$Threads")
            if ($Clean){$argsFinal+='--clean'}
            Invoke-AccordProgram $PythonPath $argsFinal
        } else {
            $stem=if($Width -eq 1920){'WhenISayWe-Silver'}else{"WhenISayWe-Silver-$Width"}
            if($Clean){$stem+='-Clean'}
            $argsFinal=@('-B','src/check.py',(Join-Path $screen ($stem+'.mp4')))
            if ($Clean){$argsFinal+='--clean'}
            Invoke-AccordProgram $PythonPath $argsFinal
        }
        if (!$Clean -and ($Width -eq 1920 -or $Width -eq 3840)) {
            Invoke-AccordProgram $PythonPath @('-B','src/playback.py','--threads',"$Threads")
        }
    }
}
finally {
    if ($exclusive){$exclusive.Dispose()}
    foreach ($key in $restore.Keys) {
        if ($null -eq $restore[$key]) { Remove-Item -LiteralPath ("Env:"+$key) -ErrorAction SilentlyContinue }
        else { [Environment]::SetEnvironmentVariable($key,$restore[$key],'Process') }
    }
    Pop-Location
}
