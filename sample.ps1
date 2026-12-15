$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Speech
$voice = New-Object System.Speech.Synthesis.SpeechSynthesizer
try {
    $voice.SetOutputToWaveFile("$env:LOCALAPPDATA\WhisperDesk\sample.wav")
    $voice.Speak("The library opens at nine in the morning. Please return the blue book before Friday. After lunch we will take the train to the city and meet our friends at the station. Remember to bring a bottle of water and a warm jacket.")
} finally {
    $voice.Dispose()
}
