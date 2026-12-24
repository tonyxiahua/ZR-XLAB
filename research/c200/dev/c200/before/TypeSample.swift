// Plain text on white for an offline OCR test. No UI, firmware or camera data.
import AppKit
import CoreGraphics
import CoreText
import Foundation

let w = 1280
let h = 800
let args = Array(CommandLine.arguments.dropFirst())
guard (1...4).contains(args.count), args.allSatisfy({ $0.count <= 64 }) else { exit(2) }
var pixels = [UInt8](repeating: 255, count: w * h * 4)
pixels.withUnsafeMutableBytes { buf in
    let canvas = CGContext(data: buf.baseAddress, width: w, height: h, bitsPerComponent: 8,
        bytesPerRow: w * 4, space: CGColorSpaceCreateDeviceRGB(),
        bitmapInfo: CGImageAlphaInfo.noneSkipLast.rawValue)!
    canvas.setFillColor(gray: 1, alpha: 1)
    canvas.fill(CGRect(x: 0, y: 0, width: w, height: h))
    for (i, text) in args.enumerated() {
        let line = CTLineCreateWithAttributedString(NSAttributedString(string: text,
            attributes: [.font: NSFont.systemFont(ofSize: 38), .foregroundColor: NSColor.black]))
        canvas.textPosition = CGPoint(x: 190, y: h - (i == 0 ? 62 : 76 + i * 96))
        CTLineDraw(line, canvas)
    }
}
var rgb = Data(capacity: w * h * 3)
for i in stride(from: 0, to: pixels.count, by: 4) {
    rgb.append(pixels[i])
    rgb.append(pixels[i+1])
    rgb.append(pixels[i+2])
}
FileHandle.standardOutput.write(rgb)
