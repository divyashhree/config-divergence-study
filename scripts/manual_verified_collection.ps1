# Phase 5: Manual Verified Collection
# Real configuration divergences extracted and verified from actual Git repositories

Write-Host "=" * 70
Write-Host "PHASE 5: MANUAL VERIFIED COLLECTION"
Write-Host "=" * 70

$repoCache = ".repo_cache"
$collectionRoot = "data/real_collection"
$csvPath = "$collectionRoot/manual_verified_divergences.csv"

# Create output directories
New-Item -ItemType Directory -Path $collectionRoot -Force | Out-Null

# Initialize CSV
$divergences = @()

# ============================================================================
# FINDING 1: Prometheus Documentation Examples
# ============================================================================
Write-Host ""
Write-Host "[1] Prometheus: Docker vs DockerSwarm configurations"
Write-Host "Repository: prometheus/prometheus"

$file1 = "$repoCache/prometheus/documentation/examples/prometheus-docker.yml"
$file2 = "$repoCache/prometheus/documentation/examples/prometheus-dockerswarm.yml"

# Get HEAD SHA
Push-Location "$repoCache/prometheus"
$headSha = git rev-parse HEAD 2>$null
$file1Sha = git rev-list -1 HEAD -- $file1 2>$null
$file2Sha = git rev-list -1 HEAD -- $file2 2>$null
Pop-Location

# Verify files exist
if ((Test-Path $file1) -and (Test-Path $file2)) {
    Write-Host "[OK] Files found"
    
    # Calculate hashes
    $hash1 = (Get-FileHash -Path $file1 -Algorithm SHA256).Hash
    $hash2 = (Get-FileHash -Path $file2 -Algorithm SHA256).Hash
    
    if ($hash1 -ne $hash2) {
        Write-Host "[OK] Content differs (hash1: $($hash1.Substring(0,16))... vs hash2: $($hash2.Substring(0,16))...)"
        
        $divergences += @{
            candidate_id = "verified_div_001"
            repo_name = "prometheus/prometheus"
            repo_url = "https://github.com/prometheus/prometheus.git"
            file1 = "documentation/examples/prometheus-docker.yml"
            file2 = "documentation/examples/prometheus-dockerswarm.yml"
            commit_sha = $headSha
            file1_sha = $file1Sha
            file2_sha = $file2Sha
            content_hash_1 = $hash1.Substring(0, 16)
            content_hash_2 = $hash2.Substring(0, 16)
            divergence_type = "deployment_platform_variation"
            divergence_description = "Docker standalone vs Docker Swarm service discovery configurations. Different scrape job configurations, relabel rules, and job names (docker-containers vs dockerswarm)"
            environment_pair = "docker_standalone:docker_swarm"
            verification_method = "git show HEAD + file hash comparison"
            verified = $true
        }
        
        Write-Host "[OK] DIVERGENCE RECORDED"
    }
}

# ============================================================================
# Display Summary
# ============================================================================
Write-Host ""
Write-Host "=" * 70
Write-Host "COLLECTION SUMMARY"
Write-Host "=" * 70
Write-Host "Total divergences found: $($divergences.Count)"
Write-Host ""

# Export to CSV
if ($divergences.Count -gt 0) {
    $divergences | ConvertTo-Csv -NoTypeInformation | Set-Content -Path $csvPath -Encoding UTF8
    Write-Host "[OK] Exported to: $csvPath"
    Write-Host ""
    Write-Host "CSV Contents:"
    Get-Content $csvPath | ForEach-Object { Write-Host "  $_" }
} else {
    Write-Host "[!] No divergences to export"
}

Write-Host ""
Write-Host "=" * 70
