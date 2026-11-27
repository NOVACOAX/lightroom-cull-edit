// Detect people (upper body + full body) and faces with macOS Vision, in display orientation.
// usage: humans <list of "key\tpath" lines> <out.jsonl>
// Boxes are normalized, origin top-left, y down, in the EXIF-rotated (displayed) frame.
import Foundation
import Vision
import ImageIO

let args = CommandLine.arguments
let lines = try! String(contentsOfFile: args[1], encoding: .utf8).split(separator: "\n").map(String.init)
var out = [String](repeating: "", count: lines.count)
let lock = NSLock()

func box(_ b: CGRect) -> [String: Double] {
    ["x": Double(b.origin.x), "y": Double(1 - b.origin.y - b.height), "w": Double(b.width), "h": Double(b.height)]
}

DispatchQueue.concurrentPerform(iterations: lines.count) { i in
    let parts = lines[i].split(separator: "\t", maxSplits: 1).map(String.init)
    let key = parts[0], path = parts[1]
    var humans: [[String: Double]] = [], faces: [[String: Double]] = []
    if let src = CGImageSourceCreateWithURL(URL(fileURLWithPath: path) as CFURL, nil),
       let img = CGImageSourceCreateThumbnailAtIndex(src, 0, [
            kCGImageSourceCreateThumbnailFromImageAlways: true,
            kCGImageSourceCreateThumbnailWithTransform: true,
            kCGImageSourceThumbnailMaxPixelSize: 1600] as CFDictionary) {
        let hr = VNDetectHumanRectanglesRequest()
        hr.upperBodyOnly = false
        let fr = VNDetectFaceRectanglesRequest()
        let h = VNImageRequestHandler(cgImage: img, options: [:])
        try? h.perform([hr, fr])
        for o in hr.results ?? [] { var d = box(o.boundingBox); d["c"] = Double(o.confidence); humans.append(d) }
        for o in fr.results ?? [] { faces.append(box(o.boundingBox)) }
    }
    let obj: [String: Any] = ["key": key, "humans": humans, "faces": faces]
    let s = String(data: try! JSONSerialization.data(withJSONObject: obj), encoding: .utf8)!
    lock.lock(); out[i] = s; lock.unlock()
}
try! out.joined(separator: "\n").write(toFile: args[2], atomically: true, encoding: .utf8)
print("done", out.count)
