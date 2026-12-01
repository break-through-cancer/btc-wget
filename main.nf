#!/usr/bin/env nextflow

nextflow.enable.dsl = 2

process WGET {
    tag "${url}"
    publishDir params.outdir, mode: 'copy'

    input:
    val url

    output:
    path '*'

    script:
    def dirs = params.keep_dirs ? '--force-directories --no-host-directories' : ''
    """
    wget --no-verbose --tries=${params.wget_tries} ${dirs} "${url}"
    """
}

workflow {
    if (!params.urls) {
        error "Please provide a list of URLs with --urls (local path or remote URL, e.g. https://example.com/urls.txt)"
    }

    def regex
    try {
        regex = java.util.regex.Pattern.compile(params.pattern ?: '')
    } catch (java.util.regex.PatternSyntaxException e) {
        error "Invalid --pattern regular expression '${params.pattern}': ${e.description}"
    }

    // Nextflow transparently stages remote (http/https/s3/...) URL lists
    urls = Channel
        .fromPath(params.urls, checkIfExists: true)
        .splitText()
        .map { it.trim() }
        .filter { it && !it.startsWith('#') }
        .filter { regex.matcher(it).find() }
        .unique()

    WGET(urls)
}
