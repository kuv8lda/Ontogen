# tail.ps1 - Windows equivalent of tail command
param(
    [Parameter(Mandatory=$true)]
    [string]$Path,
    
    [Parameter(Mandatory=$false)]
    [int]$Lines = 10,
    
    [Parameter(Mandatory=$false)]
    [switch]$Follow
)

if ($Follow) {
    Get-Content $Path -Wait -Tail $Lines
} else {
    Get-Content $Path -Tail $Lines
}
