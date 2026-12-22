// Recorta o sujeito em primeiro plano (Vision) e salva PNG com alfa, cortado no contorno.
// uso: swift recorte.swift entrada.jpg saida.png
import AppKit
import Vision
import CoreImage
let a = CommandLine.arguments
let url = URL(fileURLWithPath: a[1])
guard let ci = CIImage(contentsOf: url) else { print("ERRO leitura"); exit(1) }
let req = VNGenerateForegroundInstanceMaskRequest()
let h = VNImageRequestHandler(ciImage: ci)
do { try h.perform([req]) } catch { print("ERRO \(error)"); exit(1) }
guard let r = req.results?.first else { print("SEM SUJEITO"); exit(2) }
let buf = try! r.generateMaskedImage(ofInstances: r.allInstances, from: h, croppedToInstancesExtent: true)
let out = CIImage(cvPixelBuffer: buf)
let ctx = CIContext()
let cs = CGColorSpace(name: CGColorSpace.sRGB)!
try! ctx.writePNGRepresentation(of: out, to: URL(fileURLWithPath: a[2]), format: .RGBA8, colorSpace: cs)
print("ok \(Int(out.extent.width))x\(Int(out.extent.height)) instancias \(r.allInstances.count)")
