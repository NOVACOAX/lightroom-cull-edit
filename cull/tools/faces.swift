import Foundation
import Vision
import ImageIO

// usage: faces <list-of-"id\tpath"-file> <out.jsonl>
let args = CommandLine.arguments
let lines = try! String(contentsOfFile: args[1], encoding: .utf8).split(separator: "\n").map(String.init)
var results = [String](repeating: "", count: lines.count)
let lock = NSLock()

func eyeRatio(_ r: VNFaceLandmarkRegion2D?) -> Double? {
    guard let pts = r?.normalizedPoints, pts.count > 2 else { return nil }
    let xs = pts.map { Double($0.x) }, ys = pts.map { Double($0.y) }
    let w = xs.max()! - xs.min()!
    return w > 0 ? (ys.max()! - ys.min()!) / w : nil
}

DispatchQueue.concurrentPerform(iterations: lines.count) { i in
    let parts = lines[i].split(separator: "\t", maxSplits: 1).map(String.init)
    let id = parts[0], path = parts[1]
    var faces: [[String: Any]] = []
    if let src = CGImageSourceCreateWithURL(URL(fileURLWithPath: path) as CFURL, nil),
       let img = CGImageSourceCreateThumbnailAtIndex(src, 0, [
            kCGImageSourceCreateThumbnailFromImageAlways: true,
            kCGImageSourceCreateThumbnailWithTransform: true,
            kCGImageSourceThumbnailMaxPixelSize: 3000] as CFDictionary) {
        let land = VNDetectFaceLandmarksRequest()
        let qual = VNDetectFaceCaptureQualityRequest()
        let h = VNImageRequestHandler(cgImage: img, options: [:])
        try? h.perform([land])
        if let fs = land.results, !fs.isEmpty {
            qual.inputFaceObservations = fs
            try? h.perform([qual])
            for (k, f) in fs.enumerated() {
                let q = (qual.results?.count ?? 0) > k ? qual.results![k].faceCaptureQuality : nil
                let b = f.boundingBox
                var d: [String: Any] = ["x": b.origin.x, "y": 1 - b.origin.y - b.height, "w": b.width, "h": b.height]
                if let q = q { d["q"] = Double(q) }
                if let l = eyeRatio(f.landmarks?.leftEye) { d["le"] = l }
                if let r = eyeRatio(f.landmarks?.rightEye) { d["re"] = r }
                if let yaw = f.yaw { d["yaw"] = yaw.doubleValue }
                faces.append(d)
            }
        }
    }
    let obj: [String: Any] = ["id": Int(id)!, "faces": faces]
    let s = String(data: try! JSONSerialization.data(withJSONObject: obj), encoding: .utf8)!
    lock.lock(); results[i] = s; lock.unlock()
}
try! results.joined(separator: "\n").write(toFile: args[2], atomically: true, encoding: .utf8)
print("done", results.count)
