// Read only complete RGB24 LCD frames from stdin. No files, sockets, or camera APIs.
import CoreGraphics
import CoreML
import CoreText
import Foundation
import Vision

private let width = 1280
private let height = 800
private let size = width * height * 3
private let edition = CommandLine.arguments.dropFirst().first

private struct Word: Encodable {
    let text: String
    let confidence: Float
    let x: Int
    let y: Int
}

private func recognize(_ data: Data) throws -> [Word] {
    guard let provider = CGDataProvider(data: data as CFData),
          let image = CGImage(width: width, height: height, bitsPerComponent: 8,
                              bitsPerPixel: 24, bytesPerRow: width * 3,
                              space: CGColorSpaceCreateDeviceRGB(),
                              bitmapInfo: CGBitmapInfo(rawValue: CGImageAlphaInfo.none.rawValue),
                              provider: provider, decode: nil, shouldInterpolate: false,
                              intent: .defaultIntent) else { exit(2) }
    return try recognize(image)
}

private func recognize(_ image: CGImage) throws -> [Word] {
    let request = VNRecognizeTextRequest()
    request.recognitionLevel = .accurate
    request.usesLanguageCorrection = false
    let defaults = ["ja-JP", "zh-Hans", "zh-Hant", "en-US"]
    if let edition {
        let names = ["zh-cn-prc": "zh-Hans", "zh-cn": "zh-Hans", "zh-tw": "zh-Hant"]
        let prefix = names[edition] ?? (edition + "-")
        let supported = try request.supportedRecognitionLanguages()
        if let match = supported.first(where: { $0.hasPrefix(prefix) }) {
            request.recognitionLanguages = match == "en-US" ? [match] : [match, "en-US"]
        } else {
            request.recognitionLanguages = defaults
        }
    } else {
        request.recognitionLanguages = defaults
    }
    for (stage, devices) in try request.supportedComputeStageDevices {
        for device in devices {
            if case .cpu = device {
                request.setComputeDevice(device, for: stage)
                break
            }
        }
    }
    try VNImageRequestHandler(cgImage: image, options: [:]).perform([request])
    return (request.results ?? []).compactMap { item in
        guard let value = item.topCandidates(1).first else { return nil }
        return Word(text: value.string, confidence: value.confidence,
                    x: Int(item.boundingBox.minX * CGFloat(width)),
                    y: Int((1 - item.boundingBox.midY) * CGFloat(height)))
    }
}

// A blank frame alone may never initialize the recognition model. Exercise it
// on a local numeric control before any emulator process is allowed to start.
// No control symbols, pixels or readings are sent to the LCD reader's output.
private func checkModel() throws {
    guard let canvas = CGContext(data: nil, width: width, height: height,
                                 bitsPerComponent: 8, bytesPerRow: width * 4,
                                 space: CGColorSpaceCreateDeviceRGB(),
                                 bitmapInfo: CGImageAlphaInfo.noneSkipLast.rawValue)
    else { exit(4) }
    canvas.setFillColor(gray: 1, alpha: 1)
    canvas.fill(CGRect(x: 0, y: 0, width: width, height: height))
    canvas.textPosition = CGPoint(x: 200, y: 410)
    let control = "49382716"
    let font = CTFontCreateWithName("Helvetica" as CFString, 58, nil)
    let attributes = [NSAttributedString.Key(rawValue: kCTFontAttributeName as String): font]
    let text = NSAttributedString(string: control, attributes: attributes)
    CTLineDraw(CTLineCreateWithAttributedString(text), canvas)
    guard let image = canvas.makeImage() else { exit(4) }
    let results = try recognize(image)
    guard results.count == 1, results[0].text == control, results[0].confidence >= 0.5
    else { exit(4) }
}

do {
    var ready = false
    while true {
        var frame = Data()
        while frame.count < size {
            guard let bytes = try FileHandle.standardInput.read(upToCount: size - frame.count),
                  !bytes.isEmpty else { exit(frame.isEmpty ? 0 : 2) }
            frame.append(bytes)
        }
        try autoreleasepool {
            if !ready {
                try checkModel()
                ready = true
            }
            var json = try JSONEncoder().encode(recognize(frame))
            json.append(0x0a)
            try FileHandle.standardOutput.write(contentsOf: json)
        }
    }
} catch {
    exit(3)
}
