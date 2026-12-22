// Transcreve um WAV com o reconhecimento de fala da Apple (SpeechAnalyzer, macOS 26+), tudo no Mac.
// Uso: fala <audio.wav> <saida.json> [idioma, padrão pt-BR]
// Saída: {"palavras":[{"t0":s,"t1":s,"p":"texto","c":confiança 0–1}]}, tempos em segundos do WAV.
// Códigos de saída: 0 ok · 1 erro · 4 este Mac não tem o motor (macOS < 26 ou idioma sem suporte).
import AVFoundation
import Foundation
import Speech

func falhar(_ m: String, _ codigo: Int32 = 1) -> Never {
  FileHandle.standardError.write((m + "\n").data(using: .utf8)!); exit(codigo)
}

@available(macOS 26, *)
func transcrever(_ entrada: URL, _ saida: URL, _ idioma: String) async throws {
  guard let local = await SpeechTranscriber.supportedLocale(equivalentTo: Locale(identifier: idioma)) else {
    falhar("idioma sem suporte: \(idioma)", 4)
  }
  let transcritor = SpeechTranscriber(locale: local, transcriptionOptions: [], reportingOptions: [],
                                      attributeOptions: [.audioTimeRange, .transcriptionConfidence])
  // o modelo de fala é do sistema: o macOS baixa uma vez e guarda (não fica no painel)
  if let pedido = try await AssetInventory.assetInstallationRequest(supporting: [transcritor]) {
    FileHandle.standardError.write("baixando o modelo de fala da Apple\n".data(using: .utf8)!)
    try await pedido.downloadAndInstall()
  }
  let analisador = SpeechAnalyzer(modules: [transcritor])
  let arquivo = try AVAudioFile(forReading: entrada)

  let coleta = Task { () -> [[String: Any]] in
    var palavras: [[String: Any]] = []
    for try await resultado in transcritor.results {
      for trecho in resultado.text.runs {
        guard let faixa = trecho.audioTimeRange else { continue }
        let texto = String(resultado.text[trecho.range].characters).trimmingCharacters(in: .whitespacesAndNewlines)
        if texto.isEmpty { continue }
        palavras.append(["t0": faixa.start.seconds, "t1": faixa.end.seconds, "p": texto,
                         "c": trecho.transcriptionConfidence ?? 1])
      }
    }
    return palavras
  }
  if let ultimo = try await analisador.analyzeSequence(from: arquivo) {
    try await analisador.finalizeAndFinish(through: ultimo)
  } else {
    await analisador.cancelAndFinishNow()
  }
  let palavras = try await coleta.value
  let json = try JSONSerialization.data(withJSONObject: ["palavras": palavras])
  try json.write(to: saida)
}

let a = CommandLine.arguments
guard a.count >= 3 else { falhar("uso: fala <audio.wav> <saida.json> [idioma]", 2) }
if #available(macOS 26, *) {
  let pronto = DispatchSemaphore(value: 0)
  Task {
    do { try await transcrever(URL(fileURLWithPath: a[1]), URL(fileURLWithPath: a[2]), a.count > 3 ? a[3] : "pt-BR") }
    catch { falhar(error.localizedDescription) }
    pronto.signal()
  }
  pronto.wait()
} else {
  falhar("precisa do macOS 26 ou mais novo", 4)
}
