##
# Redistribution and use in source and binary forms, with or without
# modification, are permitted provided that the following conditions are met:
#
#   * Redistributions of source code must retain the above copyright notice,
#     this list of conditions, and the following disclaimer.
#   * Redistributions in binary form must reproduce the above copyright notice,
#     this list of conditions, and the following disclaimer in the
#     documentation and/or other materials provided with the distribution.
#   * Neither the name of the author of this software nor the name of
#     contributors to this software may be used to endorse or promote products
#     derived from this software without specific prior written consent.
#
# THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS"
# AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE
# IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE
# ARE DISCLAIMED.  IN NO EVENT SHALL THE COPYRIGHT OWNER OR CONTRIBUTORS BE
# LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR
# CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF
# SUBSTITUTE GOODS OR SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS
# INTERRUPTION) HOWEVER CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN
# CONTRACT, STRICT LIABILITY, OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE)
# ARISING IN ANY WAY OUT OF THE USE OF THIS SOFTWARE, EVEN IF ADVISED OF THE
# POSSIBILITY OF SUCH DAMAGE.
###

from supybot.test import *

import supybot.conf as conf
import supybot.registry as registry
import supybot.ircutils as ircutils

import os
from unittest import mock


class SupyConfTestCase(SupyTestCase):
    def testJoinToOneChannel(self):
        orig = conf.supybot.networks.test.channels()
        channels = ircutils.IrcSet()
        channels.add("#bar")
        conf.supybot.networks.test.channels.setValue(channels)
        msgs = conf.supybot.networks.test.channels.joins()
        self.assertEqual(msgs[0].args, ("#bar",))
        conf.supybot.networks.test.channels.setValue(orig)

    def testJoinToManyChannels(self):
        orig = conf.supybot.networks.test.channels()
        channels = ircutils.IrcSet()
        input_list = []
        for x in range(1, 30):
            name = "#verylongchannelname" + str(x)
            channels.add(name)
            input_list.append(name)
        conf.supybot.networks.test.channels.setValue(channels)
        msgs = conf.supybot.networks.test.channels.joins()
        # Double check we split the messages
        self.assertEqual(len(msgs), 2)
        # Ensure all channel names are present
        chan_list = (msgs[0].args[0] + ',' + msgs[1].args[0]).split(',')
        self.assertCountEqual(input_list, chan_list)
        conf.supybot.networks.test.channels.setValue(orig)


class DirectoriesTestCase(SupyTestCase):
    def testDirectoryExpandsUser(self):
        configured = '~/limnoria-test-dir'
        expected = os.path.expanduser(configured)
        d = conf.Directory(configured, 'help')
        mkdir = []
        with mock.patch('os.mkdir', mkdir.append), \
                mock.patch('os.path.exists', lambda path: False):
            self.assertEqual(d(), expected)
        self.assertEqual(mkdir, [expected])
        self.assertEqual(str(d), configured)

    def testPluginDirectoriesExpandUser(self):
        paths = conf.CommaSeparatedListOfDirectories([], 'help')
        paths.set('~/plugins, /opt/limnoria/plugins')
        self.assertEqual(paths(), [os.path.expanduser('~/plugins'),
                                   '/opt/limnoria/plugins'])
        self.assertEqual(str(paths), '~/plugins, /opt/limnoria/plugins')
        self.assertIn('~/plugins', paths.serialize())

    def testPluginDirectoriesUseCurrentHomeOnEachRead(self):
        paths = conf.CommaSeparatedListOfDirectories([], 'help')
        paths.setValue(['~/plugins', 'relative/plugins'])
        with mock.patch('os.path.expanduser', side_effect=lambda p: p.replace('~', '/first', 1)):
            self.assertEqual(paths(), ['/first/plugins', 'relative/plugins'])
        with mock.patch('os.path.expanduser', side_effect=lambda p: p.replace('~', '/second', 1)):
            self.assertEqual(paths(), ['/second/plugins', 'relative/plugins'])
        self.assertEqual(str(paths), '~/plugins, relative/plugins')

    def testPluginDirectoriesRemovePersistsRawValues(self):
        paths = conf.CommaSeparatedListOfDirectories([], 'help')
        paths.setValue(['~/plugins', 'relative/plugins'])
        paths().remove(os.path.expanduser('~/plugins'))
        self.assertEqual(paths(), ['relative/plugins'])
        self.assertEqual(str(paths), 'relative/plugins')

    def testPluginDirectoriesKeepConfiguredPathsWhenReassigned(self):
        paths = conf.CommaSeparatedListOfDirectories([], 'help')
        paths.setValue(['~/plugins'])
        values = paths()
        values.append('relative/plugins')
        paths.setValue(values)
        self.assertEqual(paths(), [os.path.expanduser('~/plugins'),
                                   'relative/plugins'])
        self.assertEqual(str(paths), '~/plugins, relative/plugins')
