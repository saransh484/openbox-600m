param(
    [string]$Port = "COM4",
    [int]$Baud = 38400,
    [string]$OutDir = "backup"
)

$ErrorActionPreference = "Stop"
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null

function Get-Fold16BE([byte[]]$b) {
    $sum = [uint64]0
    for ($i = 0; $i -lt $b.Length; $i += 2) {
        $hi = [uint64]$b[$i]
        $lo = if ($i + 1 -lt $b.Length) { [uint64]$b[$i + 1] } else { [uint64]0 }
        $sum += ($hi -shl 8) -bor $lo
    }
    while ($sum -gt 0xFFFF) {
        $sum = ($sum -band 0xFFFF) + ($sum -shr 16)
    }
    return [uint16]$sum
}

function Read-UntilPrompt($sp, [int]$timeoutMs = 15000) {
    $sb = New-Object System.Text.StringBuilder
    $sw = [System.Diagnostics.Stopwatch]::StartNew()
    while ($sw.ElapsedMilliseconds -lt $timeoutMs) {
        $avail = $sp.BytesToRead
        if ($avail -gt 0) {
            $chunk = $sp.ReadExisting()
            [void]$sb.Append($chunk)
            if ($sb.ToString() -match "AP#\s*$") { break }
            $sw.Restart()
        } else {
            Start-Sleep -Milliseconds 15
        }
    }
    return $sb.ToString()
}

$sp = New-Object System.IO.Ports.SerialPort $Port, $Baud, "None", 8, "One"
$sp.ReadTimeout = 5000
$sp.WriteTimeout = 5000
$sp.DtrEnable = $false
$sp.RtsEnable = $false

try {
    $sp.Open()
} catch {
    Write-Host "ERROR opening ${Port}: $($_.Exception.Message)"
    Write-Host "Close PuTTY/Tera Term/Serial Monitor on $Port and re-run."
    exit 2
}

try {
    $sp.DiscardInBuffer()
    $sp.Write("`r")
    $resp = Read-UntilPrompt $sp 3000
    if ($resp -notmatch "AP#") {
        Write-Host "Did not see AP# prompt on $Port@$Baud. Got: [$resp]"
        exit 3
    }
    Write-Host "Connected to AP# on $Port @ $Baud"

    $regions = @(
        @{ Name = "bootcode_bfc00000.bin"; Addr = 0xBFC00000; Len = 0xA000 },
        @{ Name = "hwcfg_bfc0a000.bin";    Addr = 0xBFC0A000; Len = 0x2000 },
        @{ Name = "swdef_bfc0c000.bin";    Addr = 0xBFC0C000; Len = 0x2000 },
        @{ Name = "swcfg_bfdf8000.bin";    Addr = 0xBFDF8000; Len = 0x8000 }
    )

    $chunkSz = 0x400 # 1 KB per command
    foreach ($r in $regions) {
        Write-Host ("`n=== Dumping {0} (0x{1:X8}, 0x{2:X} bytes) ===" -f $r.Name, $r.Addr, $r.Len)
        $out = New-Object System.Collections.Generic.List[byte]
        for ($off = 0; $off -lt $r.Len; $off += $chunkSz) {
            $curAddr = $r.Addr + $off
            $curLen = [Math]::Min($chunkSz, $r.Len - $off)
            $cmd = "memory show 0x{0:x8} length 0x{1:x}" -f $curAddr, $curLen
            $sp.DiscardInBuffer()
            $sp.Write("$cmd`r")
            $txt = Read-UntilPrompt $sp 15000
            $chunkBytes = New-Object System.Collections.Generic.List[byte]
            foreach ($line in ($txt -split "\r?\n")) {
                if ($line -match "^0x([0-9a-fA-F]{8}):\s+((?:[0-9a-fA-F]{2}\s+)+)") {
                    $hexParts = $matches[2].Trim() -split "\s+"
                    foreach ($h in $hexParts) {
                        if ($h.Length -eq 2 -and $chunkBytes.Count -lt $curLen) {
                            $chunkBytes.Add([Convert]::ToByte($h, 16))
                        }
                    }
                }
            }
            if ($chunkBytes.Count -ne $curLen) {
                throw "Short read at 0x$($curAddr.ToString('X8')): got $($chunkBytes.Count) / $curLen bytes"
            }
            $out.AddRange($chunkBytes)
            Write-Progress -Activity $r.Name -PercentComplete ([int](($off + $curLen) * 100 / $r.Len))
        }
        $bytes = $out.ToArray()
        $outPath = Join-Path $OutDir $r.Name
        [System.IO.File]::WriteAllBytes($outPath, $bytes)

        # Verify against router's own chksum command!
        $sp.DiscardInBuffer()
        $chkCmd = "chksum 0x{0:x8} 0x{1:x}" -f $r.Addr, $r.Len
        $sp.Write("$chkCmd`r")
        $chkTxt = Read-UntilPrompt $sp 5000
        $devSum = $null
        if ($chkTxt -match "chksum=0x([0-9a-fA-F]+)") {
            $devSum = [Convert]::ToUInt16($matches[1], 16)
        }
        $locSum = Get-Fold16BE $bytes
        $sha = (Get-FileHash -Algorithm SHA256 $outPath).Hash
        $matchStr = if ($null -ne $devSum -and $devSum -eq $locSum) { "MATCH" } else { "MISMATCH (dev=$devSum)" }
        Write-Host ("  Saved {0} ({1} B) | local=0x{2:X4} router=0x{3:X4} [{4}] | SHA256={5}" -f $r.Name, $bytes.Length, $locSum, $devSum, $matchStr, $sha)
        if ($matchStr -ne "MATCH") {
            throw "Checksum mismatch on $($r.Name)!"
        }
    }
    Write-Host "`nALL 4 UNIQUE FLASH REGIONS BACKED UP & CHECKSUM-VERIFIED!"
} finally {
    if ($sp.IsOpen) { $sp.Close() }
}
