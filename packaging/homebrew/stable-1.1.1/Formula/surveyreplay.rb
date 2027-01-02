# Local third-party tap candidate for the published Stable Python CLI core.
# No public tap, Homebrew core submission or bottle is authorized.
class Surveyreplay < Formula
  include Language::Python::Virtualenv

  desc "Compare survey forms and replay historical responses"
  homepage "https://github.com/wauprianto/SurveyReplay"
  url "https://files.pythonhosted.org/packages/8b/4f/f70f67847042e721df1b19af708793c1ab65a6a201d9121e8293ec3ff8ee/surveyreplay-1.1.1.tar.gz"
  sha256 "eb200fff46b590027f90aa816e952f398a77ea0e85247b379446aaff21671630"
  license "MIT"

  livecheck do
    url :stable
    strategy :pypi
  end

  depends_on "python@3.12"

  # Build tooling is pinned to pure Python wheels. Runtime application
  # resources below are actual checksummed sdists.
  resource "packaging" do
    url "https://files.pythonhosted.org/packages/ba/7b/5504f91c9c2733f693d7759e50ede5d27119d4da7e5836c46d3b5ff81d56/packaging-26.4-py3-none-any.whl"
    sha256 "81383611a09c1bc0b08b76e0fd5829d7c6824c65b27a6aee339da133f4233ea2"
  end

  resource "setuptools" do
    url "https://files.pythonhosted.org/packages/ef/55/6dc6d6bb953bdfc52519a0059592c52b6e3b8ad51cf8256dffceb55b0610/setuptools-84.2.1-py3-none-any.whl"
    sha256 "ca140b45d5325a9478f880e351484f62fef15f336462e449ca0c03c873d589c2"
  end

  resource "wheel" do
    url "https://files.pythonhosted.org/packages/2e/29/69cfbb602cd91690c55d38ba9fe53e6a7e76a6fa647bf38f19c138d25449/wheel-0.48.0-py3-none-any.whl"
    sha256 "3217dcc807155e45db462d7ef2431f5ddda0d7273b700d05a67b271ceb1287ab"
  end

  resource "flit-core" do
    url "https://files.pythonhosted.org/packages/f2/65/b6ba90634c984a4fcc02c7e3afe523fef500c4980fec67cc27536ee50acf/flit_core-3.12.0-py3-none-any.whl"
    sha256 "e7a0304069ea895172e3c7bb703292e992c5d1555dd1233ab7b5621b5b69e62c"
  end

  resource "defusedxml" do
    url "https://files.pythonhosted.org/packages/0f/d5/c66da9b79e5bdb124974bfe172b4daf3c984ebd9c2a06e2b8a4dc7331c72/defusedxml-0.7.1.tar.gz"
    sha256 "1bb3032db185915b62d7c6209c5a8792be6a32ab2fedacc84e01b52c51aa3e69"
  end

  resource "et-xmlfile" do
    url "https://files.pythonhosted.org/packages/d3/38/af70d7ab1ae9d4da450eeec1fa3918940a5fafb9055e934af8d6eb0c2313/et_xmlfile-2.0.0.tar.gz"
    sha256 "dab3f4764309081ce75662649be815c4c9081e88f0837825f90fd28317d4da54"
  end

  resource "openpyxl" do
    url "https://files.pythonhosted.org/packages/3d/f9/88d94a75de065ea32619465d2f77b29a0469500e99012523b91cc4141cd1/openpyxl-3.1.5.tar.gz"
    sha256 "cf0e3cf56142039133628b5acffe8ef0c12bc902d2aadd3e0fe5878dc08d1050"
  end

  resource "markupsafe" do
    url "https://files.pythonhosted.org/packages/38/9b/e422a865e1d5d57d0e509b4e0bf1c1a70a7f6382c29a5aa428df994c8bc8/markupsafe-3.0.4.tar.gz"
    sha256 "2e9ad7dd851bf45fab9f75cbff4cb493fee9979e8d8c7c9c3ee119022518edd6"
  end

  resource "jinja2" do
    url "https://files.pythonhosted.org/packages/df/bf/f7da0350254c0ed7c72f3e33cef02e048281fec7ecec5f032d4aac52226b/jinja2-3.1.6.tar.gz"
    sha256 "0137fb05990d35f1275a587e9aee6d56da821fc83491a0fb838183be43f66d6d"
  end

  def install
    # Use explicit stages because 3.12 does not bundle setuptools, and
    # implicit PEP 517 build isolation can fetch unpinned build tools.
    ENV["PIP_NO_INDEX"] = "1"
    ENV["PIP_DISABLE_PIP_VERSION_CHECK"] = "1"
    ENV["PYTHONNOUSERSITE"] = "1"
    venv = virtualenv_create(libexec, "python3.12", system_site_packages: false)
    %w[packaging setuptools wheel flit-core].each do |name|
      venv.pip_install resource(name), build_isolation: false
    end
    %w[defusedxml et-xmlfile openpyxl markupsafe jinja2].each do |name|
      venv.pip_install resource(name), build_isolation: false
    end
    venv.pip_install_and_link buildpath, build_isolation: false
  end

  test do
    require "json"
    assert_equal "surveyreplay #{version}", shell_output("#{bin}/surveyreplay --version").strip
    report = JSON.parse(shell_output("#{bin}/surveyreplay demo --format json"))
    assert_equal true, report.fetch("synthetic")
    assert_equal 45, report.fetch("result").fetch("before").fetch("estimate")
    assert_equal 50, report.fetch("result").fetch("after").fetch("estimate")
    assert_equal 5, report.fetch("result").fetch("delta")
    assert_equal 200, report.fetch("result").fetch("flow").fetch("left")
    system libexec/"bin/python", "-c",
           "import importlib.util; assert importlib.util.find_spec('PIL') is None; " \
           "assert importlib.util.find_spec('fastapi') is None"
  end
end
